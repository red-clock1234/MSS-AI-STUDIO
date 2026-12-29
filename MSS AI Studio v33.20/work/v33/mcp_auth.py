"""MCP OAuth authorization and renewal for native Windows clients."""
from base64 import urlsafe_b64encode, b64encode
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import re
import secrets
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit, urlencode, parse_qs, parse_qsl
from urllib.request import Request
import webbrowser

from knowledge import Stopped

GOOGLE_GUIDE="https://developers.google.com/workspace/guides/configure-mcp-servers#quick-setup-for-personal-use"
GOOGLE_SCOPES={
    "https://gmailmcp.googleapis.com/mcp/v1": "https://www.googleapis.com/auth/gmail.readonly",
    "https://drivemcp.googleapis.com/mcp/v1": "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/drive.file",
}
GOOGLE_CREDENTIAL="google-workspace-oauth"

def secure_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.fragment:
        raise ValueError("OAuth endpoints must use HTTPS.")
    return value

def exchange(opener, url, payload=None, form=False, headers=None):
    request = Request(secure_url(url), headers={"Accept":"application/json", **(headers or {})})
    if payload is not None:
        request.add_header("Content-Type","application/x-www-form-urlencoded" if form else "application/json")
        request.data = (urlencode(payload) if form else json.dumps(payload)).encode("utf8")
    with opener.open(request,timeout=20) as response:
        return json.loads(response.read(256_001))

def metadata(opener, resource, challenge):
    server = urlsplit(secure_url(resource))
    origin = urlunsplit((server.scheme,server.netloc,"","",""))
    keys = dict(re.findall(r'([a-z_]+)="([^"]+)"',challenge,flags=re.I))
    candidates = [keys["resource_metadata"]] if "resource_metadata" in keys else [
        origin+"/.well-known/oauth-protected-resource"+server.path.rstrip("/"),
        origin+"/.well-known/oauth-protected-resource"]
    protected = {}
    for url in dict.fromkeys(candidates):
        try:
            protected = exchange(opener,url)
            break
        except (URLError,ValueError):
            continue
    issuers = protected.get("authorization_servers",[]) or [origin]
    for issuer in issuers:
        parsed = urlsplit(secure_url(issuer))
        base = urlunsplit((parsed.scheme,parsed.netloc,"","",""))
        path = parsed.path.rstrip("/")
        for url in (base+"/.well-known/oauth-authorization-server"+path,
                    base+path+"/.well-known/openid-configuration",
                    base+"/.well-known/openid-configuration"+path):
            try:
                auth = exchange(opener,url)
                if auth["issuer"].rstrip("/")!=issuer.rstrip("/"):
                    raise ValueError("OAuth issuer mismatch.")
                secure_url(auth["authorization_endpoint"])
                secure_url(auth["token_endpoint"])
                scope = keys.get("scope") or " ".join(protected.get("scopes_supported") or [])
                return auth, protected.get("resource") or resource, scope
            except (URLError,KeyError):
                continue
    raise ValueError("OAuth metadata unavailable. Check the provider setup guide.")

def authorize(opener, url, challenge="", client_id="", client_secret="", alive=None, *, record=False):
    def check():
        if alive is not None and not alive():raise Stopped()
    check()
    google=url in GOOGLE_SCOPES
    if google:
        if not client_id or not client_secret:raise ValueError("Import a Google Desktop app OAuth credentials file first.")
        settings={"authorization_endpoint":"https://accounts.google.com/o/oauth2/v2/auth",
                  "token_endpoint":"https://oauth2.googleapis.com/token",
                  "token_endpoint_auth_methods_supported":["client_secret_post"]}
        resource,scope=url,GOOGLE_SCOPES[url]
    else:
        settings,resource,scope=metadata(opener,url,challenge)
    check()
    if "code_challenge_methods_supported" in settings and "S256" not in settings["code_challenge_methods_supported"]:
        raise ValueError("Provider does not support OAuth PKCE S256.")
    refresh_supported=url=="https://mcp.notion.com/mcp" or "refresh_token" in settings.get("grant_types_supported",[])
    offline_supported="offline_access" in settings.get("scopes_supported",[])
    if offline_supported and "offline_access" not in scope.split():
        scope=" ".join(part for part in (scope,"offline_access") if part)
    state = secrets.token_urlsafe(24)
    verifier = secrets.token_urlsafe(48)
    proof = urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
    result = {}

    class Callback(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(6)
            super().setup()

        def log_message(self,*args):
            pass

        def do_GET(self):
            address = urlsplit(self.path)
            query = parse_qs(address.query)
            expected = query.get("state",[""])[0]
            if address.path!="/oauth/callback" or not hmac.compare_digest(expected.encode(),state.encode()):
                self.send_error(400)
                return
            if "code" in query:
                result["code"] = query["code"][0]
            else:
                result["cancelled"] = True
            self.send_response(200)
            self.send_header("Content-Type","text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("이 창을 닫고 MSS AI Studio로 돌아가세요.".encode())

    with HTTPServer(("127.0.0.1",0),Callback) as listener:
        listener.timeout = 0.6
        redirect_uri = f"http://127.0.0.1:{listener.server_port}/oauth/callback"
        auth_method = "none"
        if not client_id:
            endpoint = settings.get("registration_endpoint")
            if not endpoint:
                raise ValueError("Enter an OAuth client ID from the provider setup guide.")
            registered = exchange(opener,endpoint,dict(client_name="MSS AI Studio",redirect_uris=[redirect_uri],
                                  grant_types=["authorization_code","refresh_token"] if refresh_supported or offline_supported else ["authorization_code"],
                                  response_types=["code"],token_endpoint_auth_method="none"))
            client_id = registered["client_id"]
            client_secret = registered.get("client_secret","")
            auth_method = registered.get("token_endpoint_auth_method","none")
        elif client_secret:
            methods = settings.get("token_endpoint_auth_methods_supported",["client_secret_basic"])
            auth_method = "client_secret_post" if "client_secret_post" in methods else "client_secret_basic"

        params = dict(client_id=client_id,response_type="code",redirect_uri=redirect_uri,
                      code_challenge=proof,code_challenge_method="S256",state=state,resource=resource)
        if google:
            params.pop("resource",None)
            params.update(access_type="offline",prompt="consent")
        if scope:
            params["scope"] = scope
        endpoint = urlsplit(settings["authorization_endpoint"])
        query = dict(parse_qsl(endpoint.query))
        query.update(params)
        check()
        if not webbrowser.open(urlunsplit(endpoint._replace(query=urlencode(query)))):
            raise ValueError("Could not open the sign-in page.")
        until = time.monotonic()+150
        while not result and time.monotonic()<until and (alive is None or alive()):
            listener.handle_request()
    check()
    if "code" not in result:
        raise ValueError("OAuth sign-in was cancelled or timed out.")
    form = dict(grant_type="authorization_code",code=result["code"],client_id=client_id,
                redirect_uri=redirect_uri,code_verifier=verifier,resource=resource)
    session={"token_endpoint":settings["token_endpoint"],"resource":resource,"client_id":client_id,
             "client_secret":client_secret,"auth_method":auth_method,"auth":"oauth"}
    token=token_exchange(opener,session,form)
    if record:return update_record(session,token)
    return token["access_token"]


def token_exchange(opener,session,form):
    form=dict(form)
    headers={}
    if session.get("resource") in GOOGLE_SCOPES:form.pop("resource",None)
    method=session.get("auth_method")
    secret=session.get("client_secret","")
    if method=="client_secret_post":
        form["client_secret"]=secret
    elif method=="client_secret_basic":
        from urllib.parse import quote_plus
        encoded=":".join(quote_plus(value) for value in (session["client_id"],secret))
        headers["Authorization"]="Basic "+b64encode(encoded.encode()).decode()
        form.pop("client_id",None)
    token=exchange(opener,session["token_endpoint"],form,form=True,headers=headers)
    if token.get("token_type","Bearer").lower()!="bearer" or not token.get("access_token"):
        raise ValueError("Provider did not return a Bearer access token.")
    return token

def update_record(session,token):
    session=dict(session,token=token["access_token"])
    if token.get("refresh_token"):session["refresh_token"]=token["refresh_token"]
    expires=token.get("expires_in")
    try:session["expires_at"]=time.time()+int(expires) if expires is not None else None
    except (ValueError,TypeError):session["expires_at"]=None
    return session

class Reauthorize(ValueError):
    def __init__(self):
        super().__init__("MCP sign-in expired. Reconnect in the MCP menu.")


def refresh(opener,session):
    if not session.get("refresh_token"):raise ValueError("Provider requires browser sign-in again.")
    form=dict(grant_type="refresh_token",refresh_token=session["refresh_token"],
              client_id=session["client_id"],resource=session["resource"])
    try:
        return update_record(session,token_exchange(opener,session,form))
    except HTTPError as error:
        if error.code in (400,401):
            try:details=json.loads(error.read(32000))
            except (ValueError,OSError):details={}
            finally:error.close()
            if isinstance(details,dict) and details.get("error") in ("invalid_grant","invalid_client"):
                raise Reauthorize() from error
        raise

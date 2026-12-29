"""Read a user-selected public page without loading its scripts or subresources."""
import http.client
from html.parser import HTMLParser
import ipaddress
import re
import socket
import time
from urllib.parse import urlsplit,urljoin,quote,urldefrag
from knowledge import t

class TextParser(HTMLParser):
    skip={"script","style","template","noscript","svg","nav","footer","form","iframe","head"}
    blocks={"h1","h2","h3","h4","div","p","li","article","section","tr","br"}
    def __init__(self):
        super().__init__()
        self.hidden=[]
        self.parts=[]

    def handle_starttag(self,tag,attrs):
        if tag in self.skip:
            self.hidden.append(tag)
        if not self.hidden and tag in self.blocks:
            self.parts.append("\n")

    def handle_endtag(self,tag):
        if self.hidden and tag==self.hidden[-1]:
            self.hidden.pop()

    def handle_data(self,text):
        if not self.hidden:
            self.parts.append(text)


def page(url):
    url=urldefrag(url.strip())[0]
    deadline=time.monotonic()+22
    for _ in range(5):
        parsed=urlsplit(url)
        if parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username is not None or parsed.password is not None:
            raise ValueError(t("공개 웹페이지의 http 또는 https 주소를 입력하세요.","Enter a public HTTP or HTTPS URL."))
        host=parsed.hostname.encode("idna").decode()
        https=parsed.scheme=="https"
        port=parsed.port or (443 if https else 80)
        if port not in (80,443) or "%" in host or "\\" in host:
            raise ValueError(t("일반 웹 주소만 지원합니다.","Use a standard web address."))
        records=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
        for entry in records:
            ip=ipaddress.ip_address(entry[4][0])
            ip=getattr(ip,"ipv4_mapped",None) or ip
            if not ip.is_global or ip.is_multicast:
                raise ValueError(t("공개 인터넷 주소만 사용할 수 있습니다.","Only public Internet addresses are allowed."))
        address=next((r[4][0] for r in records if r[0]==socket.AF_INET),records[0][4][0])
        cls=http.client.HTTPSConnection if https else http.client.HTTPConnection
        connection=cls(host,port,timeout=10)
        # Use the validated address for TCP and the original host for TLS.
        connection._create_connection=lambda dest,*args,**kwargs:socket.create_connection((address,port),*args,**kwargs)
        try:
            target=quote(parsed.path or "/",safe="/%:@!$&'()*+,;=-_~")
            if parsed.query:
                target+="?"+quote(parsed.query,safe="%=&?/:;+,-_.~")
            connection.request("GET",target,headers={"User-Agent":"Mozilla/5.0 MSS-AI-Studio/26","Accept":"text/html,text/plain"})
            response=connection.getresponse()
            if response.status in (301,302,303,307,308):
                url=urljoin(url,response.getheader("Location",""))
                continue
            if response.status!=200:
                raise ValueError(f"HTTP {response.status}")
            mime=response.headers.get_content_type()
            if mime not in ("text/html","text/plain","application/xhtml+xml"):
                raise ValueError(t("HTML 또는 텍스트 웹페이지를 선택하세요.","Choose HTML or plain text."))
            contents=bytearray()
            while chunk:=response.read(65536):
                contents.extend(chunk)
                if len(contents)>5_000_000 or time.monotonic()>deadline:
                    raise ValueError(t("페이지 용량 또는 시간 제한 초과","Page size or time limit exceeded"))
            encoding=response.headers.get_content_charset()
            if not encoding:
                encoding="cp949" if re.search(rb"charset=['\"]?(?:euc-kr|cp949)",contents[:2048],re.I) else "utf8"
            body=contents.decode(encoding,"replace")
            if mime!="text/plain":
                parser=TextParser()
                parser.feed(body)
                body="".join(parser.parts)
            body="\n".join(" ".join(line.split()) for line in body.splitlines() if line.strip())
            if not body or len(body)>2_000_000:
                raise ValueError(t("읽을 수 있는 본문이 없거나 너무 깁니다.","No readable content or too long."))
            return url,body
        finally:
            connection.close()
    raise ValueError(t("주소 이동이 너무 많습니다.","Too many redirects."))

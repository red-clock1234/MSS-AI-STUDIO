"""Render an offline inventory of redistributed libraries and license texts."""
from email.parser import BytesParser
from html import escape
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent/"v33"
VENDORED={
    "Babel Standalone":"preview_assets/babel/LICENSE",
    "React":"preview_assets/react/LICENSE",
    "React DOM":"preview_assets/dom/LICENSE",
    "Pretendard":"fonts/LICENSE",
    "markdown-it-py":"markdown_it/LICENSE",
    "mdurl":"mdurl/LICENSE",
    "모델 로고 / Model marks":"marks/LICENSE",
    "탐색·서비스 아이콘 / Navigation and service icons":"icons/LICENSE",
}


def row(name,version,license_files):
    details="".join(f"<h3>{escape(path)}</h3><pre>{escape(body)}</pre>" for path,body in license_files)
    caption=escape(" ".join(filter(None,(name,version))))
    if not details:
        return f'<p>{caption} · <a href="https://pypi.org/project/{escape(name)}/{escape(version)}/">배포처 / Publisher</a></p>'
    return f"<details><summary>{caption}</summary>{details}</details>"


def wheel_notice(path):
    with ZipFile(path) as wheel:
        metadata=next(name for name in wheel.namelist() if name.endswith(".dist-info/METADATA"))
        info=BytesParser().parsebytes(wheel.read(metadata),headersonly=True)
        prefix=metadata.removesuffix("METADATA")
        notices=[]
        for filename in sorted(wheel.namelist()):
            if filename.endswith("/"):continue
            names=PurePosixPath(filename).parts
            stem=PurePosixPath(filename).name.lower()
            if (filename.startswith(prefix+"licenses/") or stem.startswith(("license","licence","copying","copyright","notice"))):
                notices.append((filename.removeprefix(prefix),wheel.read(filename).decode("utf-8-sig","replace")))
    return row(info["Name"],info["Version"],notices)


def build_notices():
    parts=[row(name,"",[(path,(ROOT/path).read_text(encoding="utf-8-sig"))]) for name,path in VENDORED.items()]
    wheels={path.name:path for folder in ("doc_wheels","mcp_wheels") for path in (ROOT/folder).glob("*.whl")}
    packages=[wheel_notice(path) for _,path in sorted(wheels.items(),key=lambda pair:pair[0].casefold())]
    document="""<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>제3자 라이선스 · MSS AI Studio</title>
<style>
body{max-width:62rem;margin:2.5rem auto;padding:0 1.25rem;color:#172235;background:#fff;font:1rem/1.6 system-ui,sans-serif}
a{color:#1350b5} summary{cursor:pointer;font-weight:600;padding:.6rem 0}
details{border-bottom:1px solid #dee6ef} h3{font-size:1rem;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f9;border-radius:.5rem;padding:1rem}
</style></head>
<body><main><h1>제3자 라이선스 / Third-party licenses</h1>
<p>MSS AI Studio Windows 설치 파일에 포함된 구성요소입니다. 항목을 열면 배포본에 동봉된 라이선스와 저작권 고지를 확인할 수 있습니다.</p>
<p lang="en">These components are included in the Windows installer. Expand each item to read the notices shipped with the component.</p>
<h2>내장 리소스 / Bundled resources</h2>"""+ "".join(parts)+"""
<h2>동봉 Python 패키지 / Bundled Python packages</h2>"""+ "".join(packages)+"""
<h2>별도 다운로드 / Separate downloads</h2>
<ul>
<li><a href="https://github.com/ggml-org/llama.cpp/blob/master/LICENSE">llama.cpp</a></li>
<li><a href="https://docs.nvidia.com/cuda/eula/">NVIDIA CUDA</a></li>
<li><a href="https://docs.python.org/3/license.html">Python</a></li>
<li><a href="https://github.com/pytorch/pytorch/blob/main/LICENSE">PyTorch</a></li>
<li><a href="https://github.com/unslothai/unsloth/blob/main/LICENSE">Unsloth</a></li>
</ul>
<p>모델 약관은 앱의 ‘모델 → 다운로드’에서 모델별로 열 수 있습니다. 로고와 상표는 각 권리자에게 속합니다.</p>
<p lang="en">Model terms are linked for each model under Models → Downloads. Trademarks belong to their respective owners.</p>
</main></body></html>"""
    output=ROOT/"third-party-notices.html"
    output.write_text(document,encoding="utf-8")
    return output


if __name__=="__main__":
    print(build_notices())

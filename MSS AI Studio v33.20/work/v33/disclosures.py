"""User-facing disclosures shared by the app's chat, setup and help."""
import json
from pathlib import Path
import webbrowser

from knowledge import t

ROOT=Path(__file__).resolve().parent
MODEL_LICENSES=json.loads((ROOT/"model-licenses.json").read_text(encoding="utf-8"))
SITE_PRIVACY="https://mss-ai-studio-download.localmeadow128.chatgpt.site/#privacy"


def privacy_title():
    return t("개인정보 및 외부 전송","Privacy and external transfers")


def local_notice():
    return t("모델 실행과 추가 학습은 이 PC에서 진행됩니다. 대화와 첨부 문서는 앱 폴더에 저장될 수 있습니다.",
             "Models run and train on this PC. Chats and attachments may be saved in the app folder.")


def web_notice():
    return t("웹 검색을 켜면 검색에 쓰는 질문이 Microsoft Bing으로 전송됩니다.",
             "When web search is enabled, questions used for search are sent to Microsoft Bing.")


def mcp_notice():
    return t("외부 MCP 서비스를 사용하면 작업에 필요한 질문, 대화 일부 또는 도구 입력이 연결한 서비스로 전송될 수 있습니다.",
             "External MCP services may receive your question, relevant chat content or tool inputs needed for the task.")


def download_notice():
    return t("모델과 실행 도구를 내려받거나 업데이트를 확인할 때 Hugging Face, GitHub 등 외부 제공처에 접속합니다.",
             "Model and runtime downloads and update checks connect to providers such as Hugging Face and GitHub.")


def reply_label():
    return t("AI 생성 답변","AI-generated response")


def open_notices():
    webbrowser.open((ROOT/"third-party-notices.html").as_uri())

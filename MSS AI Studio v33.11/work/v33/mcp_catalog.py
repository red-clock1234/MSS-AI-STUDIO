"""Built-in Streamable HTTP endpoints from provider documentation."""
from collections import namedtuple

Service = namedtuple("Service","name group url auth ko en guide")
WORK, DEV, REF = "work","dev","reference"
SERVICES = [
    Service("Notion",WORK,"https://mcp.notion.com/mcp","oauth","페이지와 데이터베이스 검색","Search pages and databases","https://developers.notion.com/guides/mcp/get-started-with-mcp"),
    Service("Linear",WORK,"https://mcp.linear.app/mcp","oauth","프로젝트와 이슈 조회","Browse projects and issues","https://linear.app/docs/mcp"),
    Service("Atlassian Rovo",WORK,"https://mcp.atlassian.com/v2/mcp","oauth","Jira 이슈와 Confluence 페이지 검색","Search Jira and Confluence","https://support.atlassian.com/atlassian-ai-gateway/docs/use-atlassian-mcp-server/"),
    Service("Figma",WORK,"https://mcp.figma.com/mcp","oauth","디자인 파일의 컴포넌트와 색상 확인","Inspect design components and colors","https://developers.figma.com/docs/figma-mcp-server/remote-server-installation/"),
    Service("ClickUp",WORK,"https://mcp.clickup.com/mcp","oauth","작업공간에서 문서와 할 일 찾기","Find workspace tasks and documents","https://help.clickup.com/hc/en-us/articles/33335772678423-What-is-ClickUp-MCP"),
    Service("monday.com",WORK,"https://mcp.monday.com/mcp","oauth","보드와 항목 검색","Search boards and items","https://developer.monday.com/api-reference/docs/integrate-with-monday-mcp"),
    Service("Todoist",WORK,"https://ai.todoist.net/mcp","oauth","할 일과 프로젝트 조회","List tasks and projects","https://developer.todoist.com/"),
    Service("Stripe",WORK,"https://mcp.stripe.com","oauth","Stripe 계정 데이터와 문서 조회","Access account data and docs","https://docs.stripe.com/mcp"),
    Service("GitHub",DEV,"https://api.githubcopilot.com/mcp/","token","저장소, 이슈, PR 조회 · PAT 필요","Browse repositories, issues and PRs · PAT required","https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/customize-copilot/extend-copilot-with-tools-and-context/set-up-the-github-mcp-server"),
    Service("Vercel",DEV,"https://mcp.vercel.com","oauth","배포 상태와 빌드 로그 확인","Check deployments and build logs","https://vercel.com/docs/agent-resources/vercel-mcp"),
    Service("Supabase",DEV,"https://mcp.supabase.com/mcp?read_only=true","oauth","프로젝트와 스키마 조회 · 읽기 전용","Browse projects and schemas · read-only","https://supabase.com/docs/guides/ai-tools/mcp"),
    Service("Neon",DEV,"https://mcp.neon.tech/mcp","oauth","Postgres 프로젝트와 데이터베이스 관리","Browse Postgres projects and databases","https://neon.com/docs/ai/neon-mcp-server"),
    Service("Prisma",DEV,"https://mcp.prisma.io/mcp","oauth","Prisma 프로젝트와 DB 구조 확인","Inspect Prisma projects and schemas","https://www.prisma.io/docs/ai/tools/mcp-server"),
    Service("Netlify",DEV,"https://mcp.netlify.com/mcp","oauth","웹사이트와 배포 기록 확인","Inspect sites and deployment history","https://docs.netlify.com/build/build-with-ai/agent-setup-guides/set-up-codex-for-netlify/"),
    Service("Svelte",REF,"https://mcp.svelte.dev/mcp","none","Svelte와 SvelteKit 공식 문서 검색","Search Svelte and SvelteKit docs","https://svelte.dev/docs/ai/remote-setup"),
    Service("Nuxt",REF,"https://nuxt.com/mcp","none","Nuxt 공식 문서와 사용법 검색","Search Nuxt documentation","https://nuxt.com/docs/4.x/guide/ai/mcp"),
    Service("Microsoft Learn",REF,"https://learn.microsoft.com/api/mcp","none","Microsoft 기술 문서와 코드 검색","Search Microsoft docs and code samples","https://learn.microsoft.com/en-us/training/support/mcp-developer-reference"),
    Service("Hugging Face",REF,"https://huggingface.co/mcp","none","공개 모델, 데이터셋, 논문 찾기","Search public models, datasets and papers","https://huggingface.co/mcp"),
    Service("DeepWiki",REF,"https://mcp.deepwiki.com/mcp","none","공개 GitHub 저장소의 문서 검색","Search docs for public GitHub repos","https://docs.devin.ai/work-with-devin/deepwiki-mcp"),
    Service("Context7",REF,"https://mcp.context7.com/mcp","optional","라이브러리 문서 조회 · API 키 선택","Library docs · optional API key","https://context7.com/docs/resources/all-clients"),
]
BY_URL = {service.url: service for service in SERVICES}


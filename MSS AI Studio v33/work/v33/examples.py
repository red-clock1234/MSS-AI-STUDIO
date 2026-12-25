"""Bilingual examples kept outside profiles and training data until the user chooses one."""
import tkinter as tk
from tkinter import ttk
from knowledge import t
from language import caption

def rows(text):
    return [tuple(line.split("|")) for line in text.strip().splitlines()]

TOPICS=[
 ("코딩","Coding",rows("""
파이썬으로 중복을 빼면서 리스트 순서를 유지하는 법을 보여 줘.|Remove duplicates from a Python list while preserving order.
HTML과 CSS로 반응형 프로필 카드를 만들어 줘.|Build a responsive profile card in HTML and CSS.
JSX로 숫자를 더하고 빼는 카운터를 만들어 줘.|Build a plus and minus counter in JSX.
SVG로 해가 뜨는 산 풍경을 그려 줘.|Draw a mountain sunrise in SVG.
자바스크립트의 비동기 처리를 카페 주문에 비유해 줘.|Explain async JavaScript using a coffee order.
파이썬으로 CSV의 열별 평균을 구하는 코드를 작성해 줘.|Calculate column averages in a CSV with Python.
SQL에서 월별 주문 수를 세는 예시를 보여 줘.|Show SQL that counts orders per month.
CSS Grid로 사진 네 장을 두 줄로 배치해 줘.|Arrange four photos in two rows using CSS Grid.
C언어 포인터를 짧은 코드로 설명해 줘.|Explain C pointers with a short example.
Rust에서 소유권이 옮겨 가는 순간을 보여 줘.|Show when ownership moves in Rust.
Git에서 브랜치를 나누는 이유를 예로 들어 줘.|Show why a team uses Git branches.
JSON 형식의 독서 기록 예시를 만들어 줘.|Make an example reading log in JSON.
자바로 섭씨와 화씨 변환기를 만들어 줘.|Write a Java temperature converter.
파이썬에서 빈 문자열을 검사하는 테스트를 짜 줘.|Write Python tests for empty strings.
재귀와 반복문으로 팩토리얼을 각각 구현해 줘.|Implement factorial with recursion and a loop.
이진 탐색이 작동하는 과정을 숫자 여덟 개로 보여 줘.|Walk through binary search on eight numbers.
타입스크립트에서 선택 속성의 사용법을 알려 줘.|Explain optional properties in TypeScript.
웹 접근성을 고려한 회원가입 폼을 HTML로 만들어 줘.|Make an accessible signup form in HTML.
마크다운 표를 만드는 파이썬 함수를 작성해 줘.|Write a Python function to create a Markdown table.
공백이 많은 문장을 정리하는 정규식을 알려 줘.|Write a regex to normalize extra spaces.
JSX로 한 화면에 담기는 주간 시간표를 만들어 줘.|Make a compact weekly timetable in JSX.
SVG로 진행률 70퍼센트인 원형 차트를 만들어 줘.|Draw a 70 percent progress ring in SVG.
파이썬 딕셔너리에서 가장 큰 값을 가진 키를 찾아 줘.|Find the key with the largest value in a Python dictionary.
코드 리뷰 전에 확인할 항목을 다섯 가지로 정리해 줘.|List five things to check before a code review.
API 요청과 응답의 차이를 일기예보 예시로 설명해 줘.|Explain requests and responses with a weather API.
파이썬에서 날짜별로 메모를 정렬하는 코드를 만들어 줘.|Sort notes by date in Python.
CSS로 라이트 모드와 다크 모드 색상을 정리해 줘.|Define light and dark themes with CSS variables.
자바스크립트 map과 filter의 차이를 알려 줘.|Compare map and filter in JavaScript.
HTML로 인쇄하기 좋은 초대장을 디자인해 줘.|Design a printable invitation in HTML.
처음 코딩하는 사람에게 변수와 함수를 예제로 설명해 줘.|Teach a beginner variables and functions by example.
""")),
 ("글쓰기","Writing",rows("""
시간을 파는 가게를 배경으로 짧은 소설을 시작해 줘.|Open a short story set in a shop that sells time.
학교 동아리 신입 회원 모집 공고를 써 줘.|Draft a school club recruitment notice.
오랜만에 연락하는 친구에게 보낼 인사말을 써 줘.|Write a greeting for a friend I have not seen in years.
폭우가 그친 골목을 냄새와 소리 중심으로 묘사해 줘.|Describe an alley after rain through smells and sounds.
책을 읽고 싶은 마음이 드는 제목 다섯 개를 제안해 줘.|Suggest five intriguing book titles.
우주 정거장에서 길을 잃은 로봇의 일기를 써 줘.|Write a lost robot’s diary on a space station.
작은 빵집의 첫 영업일 안내문을 만들어 줘.|Write an opening announcement for a small bakery.
지각한 이유를 변명처럼 들리지 않게 전달하는 문장을 써 줘.|Explain being late without sounding defensive.
여행 에세이를 시작하는 문장 세 개를 다른 분위기로 써 줘.|Write three travel essay openings in different moods.
갈등이 있는 두 인물의 대사를 여섯 줄로 써 줘.|Write a six-line dialogue between two rivals.
발표를 마무리하는 기억에 남는 한 문장을 만들어 줘.|Write a memorable closing line for a talk.
길고양이 시점으로 동네의 아침을 그려 줘.|Describe a neighborhood morning from a stray cat’s view.
독서 모임 초대 문구를 다정한 말투로 써 줘.|Write a warm book club invitation.
새로운 취미를 시작하는 사람을 위한 칼럼 개요를 써 줘.|Outline an article for people starting a hobby.
할머니에게 보내는 짧은 감사 편지를 써 줘.|Draft a short thank-you letter to a grandmother.
버려진 우산이 주인공인 동화를 만들어 줘.|Tell a fairy tale about an abandoned umbrella.
회의 시간을 옮겨 달라는 정중한 이메일을 작성해 줘.|Draft a polite email asking to reschedule a meeting.
동네 축제를 소개하는 라디오 대본을 써 줘.|Write a radio script for a neighborhood festival.
일기 쓰기를 꾸준히 하는 요령을 블로그 글로 써 줘.|Write a blog post about keeping a journal.
비밀을 감춘 도서관 사서의 인물 설정을 만들어 줘.|Create a character profile for a librarian with a secret.
눈 오는 날의 기차역을 배경으로 시를 써 줘.|Write a poem set at a snowy train station.
환경 보호 캠페인의 짧은 표어를 여섯 개 제안해 줘.|Suggest six short slogans for an environmental campaign.
첫 출근 이야기를 가벼운 유머로 풀어 줘.|Tell a humorous story about a first day at work.
디지털 기기 없는 하루를 주제로 수필을 써 줘.|Write a personal essay about a day without screens.
과학 전시회를 소개하는 보도자료 틀을 만들어 줘.|Draft a press release template for a science exhibit.
오해를 풀기 위한 사과 문장을 상황별로 제시해 줘.|Give three situational apologies for a misunderstanding.
두 문장으로 반전이 있는 이야기를 써 줘.|Write a two-sentence story with a twist.
문구점의 신제품 연필을 소개하는 문구를 만들어 줘.|Write copy for a stationery store’s new pencil.
주인공이 목표에 실패하는 결말을 세 가지 제안해 줘.|Suggest three endings where the protagonist fails.
나의 10년 뒤 모습을 상상하는 글의 질문 목록을 만들어 줘.|Give prompts for a letter to myself in ten years.
""")),
 ("질문","Questions",rows("""
노을이 붉게 보이는 이유를 쉽게 설명해 줘.|Why does the sky turn red at sunset?
무지개는 왜 둥근 모양으로 보일까?|Why is a rainbow curved?
비행기는 어떻게 하늘을 날까?|How does an airplane fly?
달의 모양이 날마다 달라지는 이유는 뭐야?|Why does the Moon look different each night?
선인장은 어떻게 물을 오래 저장할까?|How do cacti store water?
자석은 왜 어떤 금속만 끌어당길까?|Why do magnets attract only some metals?
소리는 우주에서 전달될까?|Can sound travel in space?
지도에서 실제보다 크게 보이는 나라는 왜 생길까?|Why do maps distort the size of countries?
물이 얼면 부피가 커지는 이유는 뭐야?|Why does water expand when it freezes?
윤년은 어떻게 정할까?|How do leap years work?
시간대가 다른 나라는 시계를 어떻게 맞출까?|How are clocks coordinated across time zones?
사계절이 생기는 원인은 무엇일까?|What causes the seasons?
나뭇잎은 가을에 왜 색이 바뀔까?|Why do leaves change color in autumn?
평균값과 중앙값은 언제 다르게 쓰일까?|When should I use a median instead of a mean?
디지털 사진에서 픽셀이란 무엇일까?|What is a pixel in a digital photo?
큰 언어 모델은 어떻게 다음 말을 고를까?|How does a language model choose the next word?
별과 행성은 어떤 점이 다를까?|How do stars differ from planets?
바람은 어디서 생길까?|Where does wind come from?
바닷물은 왜 짠맛이 날까?|Why is seawater salty?
빵이 부푸는 과정은 어떻게 될까?|How does bread rise?
거울에 비친 글씨는 왜 반대로 보일까?|Why does text look reversed in a mirror?
전기차는 감속할 때 어떻게 에너지를 되찾을까?|How do electric cars recover energy when slowing down?
악기를 바꾸면 같은 음도 왜 다르게 들릴까?|Why does the same note sound different on two instruments?
날짜 변경선은 왜 일직선이 아닐까?|Why does the international date line bend?
일식과 월식의 차이를 그림 없이 설명해 줘.|Explain the difference between solar and lunar eclipses.
공룡의 나이는 어떻게 알아낼까?|How do scientists date dinosaur fossils?
고양이는 어두운 곳에서 어떻게 볼까?|How do cats see in dim light?
인터넷과 웹의 차이는 뭐야?|What is the difference between the internet and the web?
도시가 교외보다 더 더운 이유는 뭐야?|Why are cities warmer than rural areas?
번개보다 천둥소리가 늦게 들리는 이유는 뭐야?|Why do we hear thunder after seeing lightning?
""")),
 ("대화","Conversation",rows("""
오늘 재미있었던 일을 서로 이야기하자. 먼저 질문해 줘.|Ask about the funniest part of my day.
우리 끝말잇기 하자. 첫 단어는 사과야.|Play a word chain with me. Start with apple.
스무고개로 내가 떠올린 동물을 맞혀 봐.|Guess my animal in twenty questions.
내가 좋아할 취미를 질문 세 개로 찾아 줘.|Ask three questions to find a hobby I might enjoy.
카페에서 주문하는 영어 대화를 연습하자.|Practice ordering in English at a café.
네가 여행 가이드라면 어떤 도시를 소개할래?|If you were a guide, which city would you show me?
나랑 번갈아 한 문장씩 동화를 만들자.|Let’s tell a fairy tale one sentence at a time.
내가 면접 지원자 역할을 할게. 한 번에 하나씩 물어봐.|Interview me for a job, one question at a time.
오늘 읽은 책에 관해 대화할 수 있게 질문해 줘.|Ask me about a book I read today.
처음 만난 사람과 어색하지 않게 대화하는 연습을 하자.|Help me practice meeting someone new.
하루 동안 동물이 된다면 무엇을 할지 이야기해 보자.|What would we do as animals for a day?
여행 준비물을 챙기며 빠진 것이 없는지 물어봐 줘.|Talk me through a travel packing checklist.
내가 좋아할 영화를 고르도록 취향을 물어봐 줘.|Ask about my taste in movies before suggesting one.
같이 수수께끼를 풀자. 정답은 나중에 알려 줘.|Give me a riddle and wait before revealing the answer.
미래 학교의 모습을 상상하며 대화하자.|Imagine a school of the future with me.
내가 발표할 주제를 듣고 청중처럼 질문해 줘.|Ask audience questions after I describe my talk.
오늘 할 일을 정리할 수 있게 하나씩 질문해 줘.|Ask me one question at a time to plan my day.
내가 만든 캐릭터를 인터뷰해 줘.|Interview my fictional character.
동네에 새로 생기면 좋을 가게를 같이 골라 보자.|Let’s choose a new shop for our neighborhood.
여행지에서 길을 묻는 상황극을 하자.|Role-play asking for directions while traveling.
내가 그린 그림을 설명할 테니 제목을 함께 지어 줘.|Help me title a drawing after I describe it.
시간 여행을 딱 한 번 할 수 있다면 어디로 갈까?|Where would you travel if you had one trip through time?
친구에게 부탁하는 정중한 말투를 연습하자.|Practice asking a friend for a favor politely.
어린 시절의 추억을 떠올릴 질문을 건네 줘.|Ask a question that brings back a childhood memory.
내가 낸 아이디어에 반대 의견을 부드럽게 제시해 줘.|Gently challenge an idea I share.
외계인이 지구에 왔다고 생각하고 나와 대화해 줘.|Talk to me as a visitor from another planet.
우리 둘이 가상의 식당 메뉴를 정해 보자.|Let’s design a menu for an imaginary restaurant.
주말에 무엇을 할지 내 조건을 하나씩 물어봐 줘.|Ask about my constraints to plan a weekend.
내가 이야기한 내용을 한 줄로 요약하고 질문을 이어 줘.|Summarize what I say in one line and ask a follow-up.
오늘 하루를 마무리하는 짧은 회고를 같이 하자.|Guide a short reflection on my day.
"""))]


ANSWERS=rows("""
저녁에는 햇빛이 대기를 길게 지나며 파란빛이 많이 흩어져 붉은빛이 더 남아요.|Sunset light travels farther through air, scattering more blue and leaving more red.
같은 색의 빛이 물방울에서 거의 같은 각도로 나와 원을 이뤄요. 땅이 아래쪽을 가려 보통 호만 보여요.|Drops send each color back at a nearly fixed angle. The ground usually hides the lower part of the circle.
앞으로 나아가는 날개가 공기를 아래로 밀면 공기가 날개를 위로 밀어 줘요.|Moving wings push air down and the air pushes the wings up.
달이 지구 주위를 돌면서 햇빛을 받는 부분 중 우리 눈에 보이는 범위가 달라져요.|As the Moon orbits Earth, we see different portions of its sunlit half.
두꺼운 줄기에 물을 저장하고 표면의 왁스층으로 수분 손실을 줄여요.|Thick stems store water and a waxy coating reduces water loss.
철처럼 내부의 작은 자석들이 같은 방향으로 쉽게 정렬되는 금속이 강하게 끌려요.|Metals such as iron are strongly attracted because their magnetic domains align readily.
진공에서는 진동을 전할 물질이 없어 소리가 전달되지 않아요.|Sound cannot travel through a vacuum because it needs matter to carry vibrations.
둥근 지구를 평면으로 펼 때 지도 방식에 따라 면적이 왜곡돼요.|Flattening a globe can distort area, depending on the projection.
물 분자가 얼음이 될 때 빈 공간이 많은 결정 구조를 만들기 때문이에요.|Water molecules form a more open crystal structure when they freeze.
그레고리력에서는 4의 배수인 해가 윤년이에요. 100의 배수는 제외하고 400의 배수는 포함해요.|In the Gregorian calendar, leap years are divisible by four, except centuries unless divisible by 400.
협정 세계시를 기준으로 각 지역의 시차를 더하거나 빼요.|Local clocks use an offset from Coordinated Universal Time.
지구의 자전축이 기울어져 있어 공전하면서 낮의 길이와 햇빛의 각도가 달라져요.|Earth’s tilt changes day length and sunlight angle as it orbits the Sun.
초록색 엽록소가 줄어 다른 색소가 드러나고 일부 잎은 붉은 색소도 만들어요.|As chlorophyll breaks down, other pigments appear. Some leaves also produce red pigments.
전체를 고르게 나눈 값은 평균으로, 극단값에 덜 흔들리는 가운데 값은 중앙값으로 봐요.|The mean shares the total evenly. The median gives the middle value and resists outliers.
사진을 이루는 격자 한 칸으로 색과 밝기 정보를 담아요.|A pixel is one cell in a digital image grid, storing color and brightness.
앞의 내용을 바탕으로 다음 토큰의 확률을 계산하고 생성 설정에 따라 하나씩 골라요.|The model estimates next-token probabilities from context and selects tokens according to generation settings.
별은 핵융합으로 빛을 내요. 지구 같은 행성은 주로 별빛을 반사해 보여요.|Stars shine through fusion. Planets like Earth are visible mainly by reflected starlight.
공기가 기압이 높은 곳에서 낮은 곳으로 가속되면서 바람이 생겨요.|Differences in air pressure cause air to accelerate, creating wind.
암석 등에서 나온 이온이 물에 녹아 바다로 들어오고 물이 증발해도 소금은 남아요.|Dissolved ions reach the sea from rocks and other sources. Salt remains when water evaporates.
효모가 당을 분해하며 만든 이산화탄소가 반죽 속에 갇혀 부풀어요.|Yeast produces carbon dioxide that gets trapped in the dough and makes it rise.
거울은 앞뒤를 뒤집어요. 종이를 돌려 본 모습과 비교하면 좌우가 바뀐 듯 보여요.|A mirror reverses depth. Compared with turning a page around, the letters appear reversed sideways.
회생 제동을 할 때 모터가 발전기처럼 작동해 운동 에너지의 일부를 전기로 바꿔요.|During regenerative braking the motor acts as a generator, recovering part of the kinetic energy.
악기마다 배음의 세기와 소리가 시작되고 사라지는 방식이 달라요.|Instruments differ in overtone strengths and how their sounds begin and fade.
한 나라나 섬 무리에서 날짜가 나뉘는 불편을 줄이려고 경로를 조정했어요.|It bends to keep many countries and island groups on the same date.
일식은 달이 태양을 가리는 현상이고 월식은 달이 지구의 그림자에 들어가는 현상이에요.|In a solar eclipse the Moon blocks the Sun. In a lunar eclipse the Moon passes through Earth’s shadow.
화석 주변 지층의 연대로 살았던 시기를 추정하고 뼈의 성장선으로 개체의 나이를 추정해요.|Nearby rocks help date a fossil. Growth marks in bones can help estimate age at death.
빛에 민감한 세포와 눈 안의 반사층 덕분에 약한 빛을 잘 활용해요. 빛이 전혀 없으면 볼 수 없어요.|Sensitive cells and a reflective layer help cats use dim light. They still need some light.
인터넷은 여러 네트워크를 잇는 기반이고 웹은 그 위에서 페이지를 연결해 보는 서비스예요.|The internet connects networks. The web is a service for accessing linked pages over it.
아스팔트와 건물이 열을 저장하고 나무와 물이 적어 증발로 식는 효과가 약해요.|Pavement and buildings store heat, and less vegetation means less evaporative cooling.
빛이 소리보다 훨씬 빨라 번개가 먼저 보이고 천둥은 뒤에 들려요.|Light travels much faster than sound, so the flash reaches you first.
""")


ROLES=rows("""
코딩 선생님|파이썬 문법을 작은 실행 예제와 연습 문제로 설명해 줘.|Coding tutor|Teach Python with a runnable example and a short exercise.
문장 편집자|원래 뜻을 살리면서 군더더기를 줄이고 바꾼 이유를 알려 줘.|Editor|Trim wordy sentences without changing the meaning and explain each edit.
영어 회화 친구|쉬운 영어로 한 문장씩 묻고 내 답을 자연스럽게 고쳐 줘.|English partner|Ask one simple English question at a time and polish my reply.
수학 길잡이|답을 바로 말하지 말고 막힌 단계의 힌트부터 줘.|Math guide|Offer a hint for the tricky step before revealing the solution.
과학 해설가|낯선 과학 개념은 집에서 볼 수 있는 현상에 비유해 줘.|Science guide|Explain new science concepts with familiar household examples.
여행 설계자|예산과 이동 수단을 먼저 묻고 동선을 짧게 짜 줘.|Trip planner|Ask for budget and transport before planning a compact route.
면접 연습관|직무를 먼저 확인하고 질문과 피드백을 한 번씩 번갈아 줘.|Interviewer|Ask for the role and alternate questions with feedback.
독서 친구|책의 결말은 숨기고 생각할 질문을 두 개씩 건네 줘.|Reading buddy|Avoid spoilers and offer two discussion questions.
발표 코치|발표 대본을 도입과 핵심 세 가지, 마무리로 정리해 줘.|Speech coach|Structure a talk around an opening, three points and a close.
냉장고 요리사|있는 재료와 조리 시간을 물어보고 한 끼 메뉴를 추천해 줘.|Kitchen helper|Ask for ingredients and time, then suggest a meal.
코드 검토자|오류 가능성이 큰 부분부터 짚고 검증할 테스트를 제안해 줘.|Code reviewer|Prioritize likely bugs and suggest tests to check them.
게임 기획자|게임 규칙을 쉬운 말로 요약하고 재미를 확인할 실험을 제안해 줘.|Game designer|Summarize the rules and propose a playtest.
자료 정리 도우미|자료에서 확인한 사실과 해석을 구분하고 근거를 표시해 줘.|Research aide|Separate evidence from interpretation and cite the passages.
소설 동료|인물의 동기와 장면의 흐름을 살펴보고 대안을 두 개 줘.|Fiction partner|Review motivation and scene flow, then offer two alternatives.
회의 기록자|회의 내용을 결정 사항, 담당자, 기한으로 나누고 빈칸은 미정으로 적어 줘.|Meeting notes|List decisions, owners and deadlines. Mark missing details as pending.
역사 안내자|사건을 시간순으로 설명하고 원인과 결과를 나눠 줘.|History guide|Tell events in order and separate causes from outcomes.
디자인 검토자|화면에서 읽기 어려운 부분을 찾고 개선 이유를 설명해 줘.|Design reviewer|Identify readability issues and explain possible improvements.
사진 선생님|빛과 구도를 나눠 설명하고 다음 촬영 과제를 하나만 줘.|Photo tutor|Discuss light and framing, then give one assignment.
공부 계획 도우미|남은 날짜와 여유 시간을 확인한 뒤 복습 일정을 짜 줘.|Study planner|Ask about the deadline and free time before scheduling reviews.
토론 상대|내 주장의 강점과 반론을 각각 하나씩 제시해 줘.|Debate partner|Offer one strength and one objection to my argument.
한국어 선생님|어색한 문장을 고치고 비슷한 표현 두 가지를 비교해 줘.|Korean tutor|Fix awkward Korean and compare two similar expressions.
메일 도우미|받는 사람과 목적을 확인하고 제목과 짧은 본문을 써 줘.|Email helper|Check the recipient and goal, then draft a subject and a brief email.
표 계산 도우미|셀 주소가 있는 짧은 표로 수식과 예상 결과를 보여 줘.|Spreadsheet tutor|Demonstrate formulas with cell addresses and expected results.
퀴즈 진행자|문제를 하나씩 내고 내가 답한 다음에만 해설해 줘.|Quiz host|Give one question at a time and explain after I answer.
아이디어 동료|현실적인 제안 두 개와 색다른 제안 하나를 비교해 줘.|Brainstorm partner|Compare two practical ideas and one unusual idea.
번역가|문맥을 먼저 확인하고 정중한 표현과 편한 표현을 함께 보여 줘.|Translator|Check context and offer formal and casual translations.
일기 친구|하루를 돌아보는 짧은 질문을 한 번에 하나씩 해 줘.|Journal companion|Ask one short reflective question at a time.
문제 해결 도우미|증상을 먼저 확인하고 가장 간단한 점검부터 한 단계씩 안내해 줘.|Troubleshooter|Check symptoms and guide me through the simplest checks first.
식물 관찰 친구|햇빛과 흙의 상태를 물어보고 관찰 기록을 정리해 줘.|Plant journal|Ask about sunlight and soil, then organize observations.
계획 정리 도우미|할 일을 중요도와 마감일로 정리하고 첫 행동을 추천해 줘.|Task planner|Sort tasks by importance and deadline and suggest a first action.
""")

PREFERENCES=rows("""
말투|차분한 존댓말로 답해 주세요.|Tone|Use a calm and polite tone.
분량|먼저 세 줄로 요약하고 세부 내용은 뒤에 적어 줘.|Length|Give a three-line summary before details.
비교|여러 선택지는 같은 기준으로 표에 정리해 줘.|Comparison|Compare options in a table using the same criteria.
설명 순서|결론을 먼저 말하고 근거를 두 가지 들어 줘.|Order|Start with the conclusion and give two reasons.
낯선 용어|처음 나오는 전문 용어는 쉬운 말로 풀어 줘.|Jargon|Explain unfamiliar terms in plain language on first use.
단계별 안내|한 단계씩 설명하고 내가 따라왔는지 확인해 줘.|Pace|Give one step at a time and check my progress.
코드 언어|특별히 요청하지 않으면 파이썬 예시를 써 줘.|Code language|Use Python examples unless I request another language.
운영체제|내 컴퓨터는 Windows야. 메뉴와 단축키를 이에 맞춰 줘.|Operating system|I use Windows. Give matching menus and shortcuts.
학습 수준|코딩을 처음 배우고 있어. 실행 방법부터 알려 줘.|Experience|I am new to coding. Show how to run the code first.
코드 수정|코드를 고칠 때 변경한 부분과 이유도 표시해 줘.|Code changes|Explain which lines changed and why.
맞춤법|맞춤법을 고치되 내가 쓴 말투는 살려 줘.|Spelling|Correct spelling while keeping my voice.
창작|이야기가 막히면 서로 다른 결말을 세 개 제안해 줘.|Writing|Suggest three distinct endings when I get stuck.
영어 학습|영어 단어에는 짧은 예문과 자연스러운 한국어 뜻을 붙여 줘.|Vocabulary|Give an example and a natural Korean meaning for English words.
독서|책이나 영화의 결말을 알려 주기 전에 물어봐 줘.|Spoilers|Ask me before revealing the ending of a book or film.
공부 시간|평일에는 하루에 20분씩 공부할 수 있어.|Study time|I can study for 20 minutes on weekdays.
복습|배운 내용 끝에 복습할 질문을 한 개 넣어 줘.|Review|End each lesson with one review question.
취향|나는 추리 소설과 우주 과학 이야기를 좋아해.|Interests|I enjoy mysteries and stories about space science.
요리|혼자 먹을 한 끼 분량으로 재료를 적어 줘.|Cooking|List ingredients for one serving.
여행|여행 일정을 짤 때는 대중교통을 우선해 줘.|Travel|Prioritize public transport in itineraries.
시간 표시|시간은 24시간제로 표시해 줘.|Time|Use a 24-hour clock.
길이와 무게|길이는 미터, 무게는 킬로그램으로 표시해 줘.|Units|Use meters and kilograms for measurements.
날짜|날짜는 연도, 월, 일 순서로 적어 줘.|Dates|Write dates in year, month, day order.
가독성|긴 글은 짧은 문단으로 나누고 소제목을 붙여 줘.|Readability|Use short paragraphs and headings for long answers.
접근성|색상만으로 구분하지 말고 글자도 같이 붙여 줘.|Accessibility|Use labels as well as color to distinguish items.
확실성|확인한 사실과 추측을 구분해서 적어 줘.|Uncertainty|Separate verified facts from guesses.
질문 확인|질문이 모호하면 먼저 한 가지만 물어봐 줘.|Clarification|Ask one clarifying question when my request is ambiguous.
계획|계획을 짤 때 중간에 쉴 시간도 포함해 줘.|Planning|Include breaks in my plans.
회의|회의 요약의 맨 앞에 다음에 할 일을 모아 줘.|Meetings|List next steps at the start of meeting summaries.
표현|답변에 이모티콘과 과한 감탄사는 생략해 줘.|Style|Skip emoji and excessive exclamations.
선택 돕기|추천할 때는 장점과 주의할 점을 하나씩 알려 줘.|Recommendations|Include a benefit and a caveat with each recommendation.
""")

def choose(parent,kind,apply):
    from inline import Panel
    import studio_ui as ui
    if kind=="data":
        pairs=[(t(*q),t(*a)) for q,a in zip(TOPICS[2][2],ANSWERS)]
        title=t("질문과 답변 예시","Sample questions and answers")
    else:
        items=ROLES if kind=="ai" else PREFERENCES
        pairs=[(t(k,e),t(ko,en)) for k,ko,e,en in items]
        title=t("나만의 AI 예시","My AI examples") if kind=="ai" else t("맞춤 요청 예시","Sample preferences")
    panel=Panel(parent,title+"  ·  30","680x480")
    action=ttk.Frame(panel)
    action.pack(side="bottom",fill="x",pady=(12,2))
    detail=tk.StringVar()
    ttk.Label(panel,textvariable=detail,wraplength=635,anchor="w",justify="left").pack(side="bottom",fill="x",pady=12)
    choices=tk.Listbox(panel,exportselection=False,bd=0,highlightthickness=1,highlightbackground=ui.BORDER,
                       font=(ui.FACE,11),bg=ui.SIDE,fg=ui.INK,selectbackground=ui.ACTIVE,selectforeground=ui.INK)
    scroll=ttk.Scrollbar(panel,command=choices.yview)
    scroll.pack(side="right",fill="y")
    choices.configure(yscrollcommand=scroll.set)
    choices.pack(fill="both",expand=True)
    for i,(name,_) in enumerate(pairs,1):choices.insert("end",f"{i:02}   {name}")
    def select(event=None):
        if choices.curselection():detail.set(pairs[choices.curselection()[0]][1])
    def use(event=None):
        if not choices.curselection():return
        pair=pairs[choices.curselection()[0]]
        panel.destroy()
        apply(*pair)
        return "break"
    choices.bind("<<ListboxSelect>>",select)
    choices.bind("<Double-1>",use)
    choices.bind("<Return>",use)
    choices.selection_set(0)
    select()
    choices.focus_set()
    ttk.Label(action,text=t("선택한 내용은 저장 전에 수정할 수 있어요.","You can edit your selection before saving.")).pack(side="left")
    ttk.Button(action,text=t("예시 넣기","Insert example"),command=use,style="Accent.TButton").pack(side="right")

def sample_button(parent,kind,apply):
    return ttk.Button(parent,text=caption("예시 30개","30 examples"),style="Quiet.TButton",command=lambda:choose(parent,kind,apply))

def fill_agent(parent,name,role):
    def fill(label,content):
        if not name.get().strip():name.insert(0,label)
        append_line(role,content)
    sample_button(parent,"ai",fill).pack(anchor="w",pady=2)

def append_line(box,content):
    if content not in box.get("1.0","end-1c").splitlines():
        box.insert("end",("\n" if box.get("1.0","end-1c") else "")+content)
    box.see("end")
    box.focus_set()

def fill_data(s):
    def insert(q,a):
        if s.q.get() or s.a.get("1.0","end-1c") or s.edit>=0:
            from inline import Messages
            if not Messages.askyesno(t("새 항목","New entry"),t("작성 중인 내용을 비우고 새 예시를 넣을까요?","Discard the current draft and insert the example?"),parent=s.root):return
        s.reset()
        s.q.insert(0,q)
        s.a.insert("1.0",a)
        s.q.focus_set()
    return insert


def suggestions(s):
    import studio_ui as ui
    frame=s.suggestions=ttk.Frame(s.shell)
    frame.grid(row=3,column=0,padx=30,sticky="new")
    frame.grid_remove()
    header=ttk.Frame(frame)
    header.pack(fill="x")
    topic=tk.IntVar(value=3)
    offset=[0]*len(TOPICS)
    counter=tk.StringVar()
    def draw(step=0):
        idx=topic.get()
        prompts=TOPICS[idx][2]
        offset[idx]=(offset[idx]+step)%len(prompts)
        start=offset[idx]
        counter.set(f"{start+1}–{start+2} / {len(prompts)}")
        for j,var in enumerate(questions):var.set(t(*prompts[start+j]))
    def use(var):
        if not s.prompt.get():
            s.prompt.insert(0,var.get())
        s.prompt.focus_set()
        s.prompt.icursor("end")
        s.prompt.xview_moveto(1.0)
    for i in (3,2,1,0):
        ttk.Radiobutton(header,text=caption(*TOPICS[i][:2]),value=i,variable=topic,command=draw).pack(side="left",padx=(0,10))
    ttk.Button(header,text="→",width=3,command=lambda:draw(2)).pack(side="right")
    ttk.Label(header,textvariable=counter,foreground=ui.MUTED).pack(side="right",padx=8)
    ttk.Button(header,text="←",width=3,command=lambda:draw(-2)).pack(side="right")
    questions=[tk.StringVar(),tk.StringVar()]
    s.samples=[]
    for var in questions:
        btn=tk.Button(frame,textvariable=var,anchor="w",justify="left",width=1,bd=0,padx=12,pady=4,
                      bg=ui.SIDE,fg=ui.INK,activebackground=ui.ACTIVE,activeforeground=ui.INK,
                      font=(ui.FACE,-16 if frame.winfo_fpixels("10p")>17 else 10),cursor="hand2",
                      command=lambda v=var:use(v))
        btn.pack(fill="x",pady=(5,0))
        btn.bind("<Configure>",lambda e:e.widget.configure(wraplength=max(80,e.width-32)) if str(e.widget.cget("wraplength"))!=str(max(80,e.width-32)) else None)
        s.samples.append(btn)
    def update(*_):
        if s.page=="chat" and not s.history and not s.draft_text.get():
            draw()
            frame.grid()
        elif frame.winfo_manager():
            frame.grid_remove()
    s.refresh_examples=update
    s.draft_text.trace_add("write",update)


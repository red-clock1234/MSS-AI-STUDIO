import json
from pathlib import Path
path=Path(__file__).with_name("language.json")
preferences={"ui":"ko","reply":"ko"}
try:
    saved=json.loads(path.read_text(encoding="utf8"))
    if saved.get("ui") in ("ko","en"):preferences["ui"]=saved["ui"]
    if saved.get("reply") in ("ko","en","all"):preferences["reply"]=saved["reply"]
except (OSError,ValueError,AttributeError):pass

def store(ui,reply):
    data=dict(ui=ui,reply=reply)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data),encoding="utf8")
    tmp.replace(path)
    preferences.update(data)

def tr(label):
    return EN.get(label,label) if preferences["ui"]=="en" else label

EN={"이전 메시지 더 보기":"Show earlier messages",'빈 답변입니다. 추론을 끄고 다시 시도하세요.':'Empty reply. Turn off thinking and retry.','최근 채팅  ·  Ctrl+F':'Recent chats  ·  Ctrl+F','준비 완료': 'Ready',
 '채팅': 'Chat',
 '프로필': 'Profile',
 '프로필 선택': 'Select profile',
 '개인 맞춤 설정': 'Personalize',
 '프로필 추가': 'Add profile',
 '프로필데이터 저장': 'Save profile data',
 '프로필 가져오기': 'Import profile',
 '저장된 질문·답변 데이터 · 아래 검색창으로 내용을 찾고 항목을 선택해 확인·수정하세요.': 'Search your saved questions and answers, then select an item to edit.',
 '선택 삭제': 'Delete',
 '선택 JSON 내보내기': 'Export selected JSON',
 '질문': 'Question',
 '답변': 'Answer',
 '추가 / 수정 적용': 'Save changes',
 '새 항목': 'New item',
 '전체 JSON 내보내기': 'Export all JSON',
 '학습데이터 가져오기 (JSON, JSONL, CSV)': 'Import data (JSON, JSONL, CSV)',
 '추가 학습 시작': 'Start training',
 '선택 항목 학습': 'Train selection',
 '학습 모델 GGUF 내보내기': 'Export trained model to GGUF',
 '학습 캐시 및 VRAM 해제': 'Release training cache and VRAM',
 '공통 실행 환경': 'Runtime and training',
 'GGUF 실행 환경 다운로드': 'Download GGUF runtime',
 '일반 4비트 학습 환경 설치': 'Install standard 4-bit environment',
 '4비트 학습 환경 설치 중': 'Installing 4-bit environment',
 'Unsloth 가속 환경 설치 · 기본': 'Install Unsloth acceleration · Default',
 'Unsloth 가속 환경 설치 중': 'Installing Unsloth acceleration',
 '모델 탭 열기': 'Open models',
 '설치 로그 보기': 'Installation log',
 '에러 로그 보기 · 복사': 'View and copy error logs',
 '선택 기록의 질문·답변 수정 후 학습': 'Edit and retrain selected pair',
 '데이터': 'Data',
 '모델': 'Models',
 '설치': 'Setup',
 '학습 정보': 'Training history',
 '답변에 적용할 설정': 'Response preferences',
 '개인 맞춤 설정 저장': 'Save preferences',
 '학습 데이터 추가': 'Add to training data',
 '질문 ': 'Question ',
 '  |  답변 ': '  /  Answer ',
 '확인할 수 있는 학습 기록이 없습니다.': 'No training history yet.',
 '학습 정보 변경': 'Edit training history',
 '수정한 내용으로 추가 학습': 'Train with changes',
 '도움말': 'Help',
 '모델 탭에서 용도와 크기를 함께 선택하면 조건에 맞는 모델 2개가 표시됩니다. 모델을 고르고 모델 다운로드를 누르면 채팅과 학습에 필요한 파일을 함께 받습니다. 모델 사용을 누르면 채팅과 추가 학습에 같은 모델을 선택합니다.\n\n': 'Choose a '
                                                                                                                                      'purpose and '
                                                                                                                                      'size in '
                                                                                                                                      'Models to '
                                                                                                                                      'find two '
                                                                                                                                      'matches. '
                                                                                                                                      'Download '
                                                                                                                                      'includes both '
                                                                                                                                      'chat and '
                                                                                                                                      'training '
                                                                                                                                      'files. Select '
                                                                                                                                      'Use model to '
                                                                                                                                      'start '
                                                                                                                                      'chatting.\n'
                                                                                                                                      '\n',
 '처음 한 번은 설치에서 채팅에 필요한 GGUF 실행 환경과 추가 학습에 필요한 Unsloth 가속 환경을 준비하세요. 학습은 채팅 또는 데이터에서 시작합니다. 같은 모델은 마지막 학습 후 5분간 재사용하며 채팅 모델을 실행하면 해제됩니다. 추론 스위치는 전환을 지원하는 템플릿에서만 동작합니다.\n\n': 'Install '
                                                                                                                                                                             'the '
                                                                                                                                                                             'GGUF '
                                                                                                                                                                             'runtime '
                                                                                                                                                                             'and '
                                                                                                                                                                             'Unsloth '
                                                                                                                                                                             'in '
                                                                                                                                                                             'Setup. '
                                                                                                                                                                             'Train '
                                                                                                                                                                             'from '
                                                                                                                                                                             'Chat '
                                                                                                                                                                             'or '
                                                                                                                                                                             'Data. '
                                                                                                                                                                             'The '
                                                                                                                                                                             'model '
                                                                                                                                                                             'stays '
                                                                                                                                                                             'in '
                                                                                                                                                                             'memory '
                                                                                                                                                                             'for '
                                                                                                                                                                             'five '
                                                                                                                                                                             'minutes '
                                                                                                                                                                             'after '
                                                                                                                                                                             'training. '
                                                                                                                                                                             'Thinking '
                                                                                                                                                                             'requires '
                                                                                                                                                                             'model '
                                                                                                                                                                             'support.\n'
                                                                                                                                                                             '\n',
 '채팅방 삭제는 현재 열린 대화를 삭제합니다. 대화 데이터 자동 저장은 기본으로 꺼져 있습니다. 채팅 상단의 대화 설정에서 자동 저장과 새 답변으로 이동을 각각 켜거나 끌 수 있습니다. 맨 위와 맨 아래 버튼은 이동 설정과 관계없이 사용할 수 있습니다.\n\n': 'Chat '
                                                                                                                                                     'settings '
                                                                                                                                                     'control '
                                                                                                                                                     'auto-save '
                                                                                                                                                     'and '
                                                                                                                                                     'scrolling. '
                                                                                                                                                     'Use '
                                                                                                                                                     'the '
                                                                                                                                                     'language '
                                                                                                                                                     'menu '
                                                                                                                                                     'to '
                                                                                                                                                     'set '
                                                                                                                                                     'display '
                                                                                                                                                     'and '
                                                                                                                                                     'response '
                                                                                                                                                     'languages '
                                                                                                                                                     'independently.\n'
                                                                                                                                                     '\n',
 '입력창 명령어\n/json  전체 JSON 역출력\n/model  학습 모델 GGUF 역출력\n/train-file  파일 가져오기 후 추가 학습\n/import  학습데이터 가져오기 (JSON, JSONL, CSV)\n/train  저장된 데이터로 학습\n/save  마지막 대화 저장': 'Commands\n'
                                                                                                                                                                     '/json  '
                                                                                                                                                                     'Export '
                                                                                                                                                                     'all '
                                                                                                                                                                     'data\n'
                                                                                                                                                                     '/model  '
                                                                                                                                                                     'Export '
                                                                                                                                                                     'trained '
                                                                                                                                                                     'model\n'
                                                                                                                                                                     '/train-file  '
                                                                                                                                                                     'Import '
                                                                                                                                                                     'and '
                                                                                                                                                                     'train\n'
                                                                                                                                                                     '/import  '
                                                                                                                                                                     'Import '
                                                                                                                                                                     'data\n'
                                                                                                                                                                     '/train  '
                                                                                                                                                                     'Train '
                                                                                                                                                                     'saved '
                                                                                                                                                                     'data\n'
                                                                                                                                                                     '/save  '
                                                                                                                                                                     'Save '
                                                                                                                                                                     'last '
                                                                                                                                                                     'exchange',
 '작업 중': 'Busy',
 '현재 작업이 끝난 뒤 다시 시도하세요.': 'Try again after the current task finishes.',
 '학습 모델과 토큰 캐시를 해제했습니다.': 'Training model and token cache released.',
 '학습 메모리 해제 중': 'Releasing training memory',
 '추론 ': 'Thinking ',
 '켜짐': 'On',
 '꺼짐': 'Off',
 ' · 경과 ': ' · Elapsed ',
 '채팅 답변 취소 중': 'Cancelling reply',
 '작업 중단 및 종료 준비 중': 'Stopping and closing',
 '작업 종료 후 자동으로 닫기': 'Close when finished',
 '작업 취소 요청 중': 'Cancellation requested',
 '채팅 답변을 취소했습니다. 계속하려면 모델을 실행하세요.': 'Reply cancelled. Restart the model to continue.',
 '작업 완료': 'Complete',
 '작업 오류 · 설치에서 에러 로그 보기': 'Task failed · See logs in Setup',
 '작업 오류': 'Task error',
 '\n\n설치에서 복사 가능한 에러 로그를 확인할 수 있습니다.': '\n\nView and copy the log in Setup.',
 '작업을 취소했습니다.': 'Task cancelled.',
 '채팅 또는 데이터 저장 오류': 'Could not save chat or data',
 '저장 오류': 'Save error',
 '답변을 받지 못했습니다. ': 'Could not get a reply. ',
 '업데이트 권장': 'Update available',
 ' 새 버전이 있습니다.': ' is available.',
 '지금 업데이트': 'Update now',
 '나중에': 'Later',
 '실행': 'Run',
 '모델 찾기': 'Find model',
 '궁금한 내용을 입력해 보세요.': 'Ask a question to get started.',
 '아래에서 모델을 실행하고 대화를 시작하세요.': 'Run a model below to start chatting.',
 '모델 찾기에서 첫 모델을 선택하세요.': 'Select your first model in Models.',
 '현재 답변이 완료된 뒤 채팅을 전환하세요.': 'Wait for the reply before changing chats.',
 '프로필 이름': 'Profile name',
 '새 채팅': 'New chat',
 '현재 채팅 · ': 'Current · ',
 '채팅방 삭제': 'Delete chat',
 '현재 채팅방에 삭제할 대화가 없습니다.': 'This chat is already empty.',
 '’ 채팅방과 작성 중인 글을 삭제할까요?': '’ — delete this chat and its draft?',
 '채팅방 삭제 오류': 'Could not delete chat',
 '프로필 · ': 'Profile · ',
 '모델 설정 저장 오류': 'Could not save model settings',
 ' 실행 중': ' is running',
 '진행 중인 모델 작업이 끝난 뒤 실행하세요.': 'Wait for the model task to finish.',
 '왼쪽 아래 설치에서 GGUF 실행 환경을 다운로드하세요.': 'Download the GGUF runtime in Setup.',
 '모델 실행 실패.\n': 'Model launch failed.\n',
 '채팅 모델 실행 중 · ': 'Running · ',
 '모델 로딩 시간 초과. 설치에서 모델 실행 로그를 확인하세요.': 'Loading timed out. See model log in Setup.',
 '채팅 모델 실행 중': 'Starting chat model',
 '현재 모델 작업이 끝난 뒤 메시지를 보낼 수 있습니다.': 'Wait for the model task to finish before sending.',
 '먼저 모델을 실행하세요.': 'Run a model first.',
 '현재 선택한 모델을 실행한 뒤 메시지를 보내세요.': 'Start the selected model before sending.',
 '대화 데이터 자동 저장 · ': 'Auto-save to data · ',
 '새 답변으로 자동 이동 · ': 'Follow replies · ',
 'GGUF 실행 환경이 이미 설치되어 있습니다.': 'GGUF runtime is already installed.',
 '다운로드': 'Download',
 'GGUF 실행 환경을 교체하려면 실행 중인 채팅 모델을 종료해야 합니다. 계속할까요?': 'Stop the running model to replace the runtime?',
 'GGUF 실행 환경 다운로드 중': 'Downloading GGUF runtime',
 '모델 파일 목록 확인 중': 'Checking available files',
 '이전 모델': 'Legacy models',
 '개': '',
 '이전': 'Legacy',
 '모델 파일 준비 완료': 'Model files ready',
 '채팅 실행 가능 · 모델 다운로드로 나머지 파일 준비': 'Chat ready · Download to complete training files',
 '모델 다운로드로 채팅과 학습에 필요한 파일 받기': 'Download to prepare chat and training files',
 ' GB  ·  학습 가중치 약 ': ' GB  ·  Training weights ~',
 '\n원본 평가  ': ' \nOriginal model scores  ',
 '  ·  2K KV 추정 ': '  ·  2K KV estimate ',
 '이전 모델  ·  기존 파일 및 학습 기록 호환': 'Legacy model · Existing files and training records supported',
 '모델 다운로드': 'Download model',
 '기본 채팅 파일과 필요한 학습 가중치는 약 ': 'Estimated chat and training download size is ',
 ' GB입니다. ': ' GB. ',
 '학습 중에는 추가 VRAM이 필요합니다. 다운로드할까요?': 'Training requires extra VRAM. Download now?',
 ' 모델 준비 완료': ' ready',
 ' 모델 다운로드 중': ' download',
 '진행 중인 모델 작업이 끝난 뒤 전환하세요.': 'Wait for the current task to finish.',
 '모델 다운로드를 눌러 선택한 모델을 준비하세요.': 'Download the selected model first.',
 '모델 선택 완료 · 설치에서 GGUF 실행 환경을 준비하세요.': 'Selected. Install the GGUF runtime in Setup.',
 '같은 이름의 파일이 있습니다.': 'A file with this name already exists.',
 '선택한 파일이 GGUF 형식이 아닙니다.': 'This is not a GGUF file.',
 'GGUF 가져오기': 'Import GGUF',
 'GGUF 모델 가져오는 중': 'Importing GGUF',
 '데이터 변경을 되돌렸습니다.': 'Data change undone.',
 '삭제': 'Delete',
 '선택 항목을 삭제할까요?': 'Delete selected items?',
 '질문·답변 학습 파일 선택': 'Select a training file',
 '학습 데이터': 'Training data',
 '학습 데이터 ': 'Imported ',
 '개 가져옴 · 전체 ': ' · Total ',
 '가져오기': 'Import',
 '데이터 저장 오류': 'Could not save data',
 '데이터 저장': 'Save data',
 '새 질문·답변 ': 'Saved ',
 '개를 저장했습니다.': ' new pairs.',
 '대화에서 질문·답변 ': 'Saved ',
 '개를 데이터에 저장했습니다.': ' chat pairs to data.',
 '대화 선택 학습': 'Train from chat',
 '이 프로필에 학습할 질문·답변 대화가 없습니다.': 'No complete exchanges in this chat.',
 '학습할 대화를 클릭하세요. 여러 대화를 선택할 수 있습니다.': 'Select one or more exchanges to train.',
 '. 질문 ': '. Question ',
 '선택한 대화 학습': 'Train selection',
 '닫기': 'Close',
 '선택한 대화 ': 'Train ',
 '개 학습': ' exchanges',
 '질문\n': 'Question\n',
 '\n\n답변\n': '\n\nAnswer\n',
 '모델 선택': 'Select model',
 '모델 탭에서 모델을 다운로드한 뒤 모델 사용을 누르세요.': 'Download a model in Models and select Use model.',
 '일반 4비트 QLoRA': 'Standard 4-bit QLoRA',
 'Unsloth 4비트 가속': 'Unsloth 4-bit acceleration',
 '질문·답변 ': 'Select a model to train on ',
 '개를 학습할 모델을 선택하세요.': ' pairs.',
 '파일 받기 필요': 'Download required',
 '모델 파일 준비됨': 'Files ready',
 ' · 학습 가중치 약 ': ' · Weights ~',
 ' GB · 추가 VRAM 필요': ' GB · Additional VRAM required',
 '이 모델에 빠진 파일을 받은 뒤 학습을 시작합니다.': 'Missing files will be downloaded before training.',
 '이미 설치된 모델 파일로 학습을 시작합니다.': 'Training will use installed files.',
 '4비트 학습 환경을 먼저 설치합니다.': 'The 4-bit environment will be installed.',
 'Unsloth 가속 패키지를 한 번 설치합니다.': 'Unsloth will be installed once.',
 '학습 직전에 실행 중인 채팅 모델을 종료합니다.': 'The chat model will stop before training.',
 '학습 시작': 'Start training',
 '취소': 'Cancel',
 '추가 학습 모델 선택': 'Training model',
 '저장된 학습 데이터가 없습니다.': 'No saved training data.',
 '학습할 항목을 선택하세요.': 'Select items to train.',
 '학습': 'Training',
 '의 필요한 파일 준비 중': ' files being prepared',
 ' 추가 학습 준비 중': ' training setup',
 '내보내기': 'Export',
 '의 추가 학습을 먼저 완료하세요.': ' needs training first.',
 '모델 탭에서 현재 모델의 다운로드를 완료하세요.': 'Finish downloading the model in Models.',
 '설치에서 4비트 학습 환경을 준비하세요.': 'Install the 4-bit environment in Setup.',
 'GGUF 크기': 'GGUF format',
 'q4_k_m (추천), q8_0, f16 중 선택': 'Choose q4_k_m (recommended), q8_0 or f16',
 '크기': 'Size',
 '지원하는 크기를 선택하세요.': 'Select a supported size.',
 'GGUF 저장 위치 선택': 'Choose GGUF destination',
 '모델 변환에 인터넷과 추가 디스크 공간이 필요할 수 있습니다. 진행할까요?': 'Conversion requires internet access and extra disk space. Continue?',
 '내보내기 완료': 'Export complete',
 '저장 위치\n': 'Saved to\n',
 'GGUF 모델 변환 중': 'Converting to GGUF',
 '프로필 형식 오류': 'Invalid profile format',
 '에러 로그': 'Error log',
 '설치 로그': 'Installation log',
 '학습 로그': 'Training log',
 '모델 실행 로그': 'Model server log',
 'GGUF 내보내기 로그': 'GGUF export log',
 'MSS AI Studio · 로그 보기': 'MSS AI Studio · Logs',
 '저장된 로그가 없습니다.': 'No log saved.',
 '최근 로그 250 KB를 표시합니다.\n\n': 'Showing the latest 250 KB.\n\n',
 '복사됨': 'Copied',
 '새로고침': 'Refresh',
 '전체 복사': 'Copy all',
 '저장 후 종료': 'Save and exit',
 '채팅과 작성 중인 글을 저장했습니다. 진행 중인 작업을 취소할까요?\n\n': 'Chat and draft saved. Cancel the running task?\n\n',
 '예: 작업을 중단한 뒤 종료\n아니요: 작업이 끝나면 종료\n취소: 앱 계속 사용': 'Yes — stop and exit\nNo — exit when finished\nCancel — stay in the app',
 '작업 정리 중': 'Finishing tasks',
 '종료 예약 취소': 'Cancel exit',
 '이미 실행 중입니다. 열린 MSS AI Studio 창에서 작업 상태를 확인하세요.': 'Already running. Check your open MSS AI Studio window.',
 '최근 채팅': 'Recent chats',
 '대화 설정': 'Chat settings',
 '무엇을 도와드릴까요?': 'How can I help?',
 '작업 취소': 'Cancel task',
 '메시지를 입력하세요': 'Type a message',
 '＋ 도구': '＋ Tools',
 '용도': 'Purpose',
 '전체 비교표': 'Compare all',
 '모델 사용': 'Use model',
 '다른 양자화 선택': 'Other formats',
 '학습 가중치': 'Weights',
 '파일': 'Files',
 '학습데이터 가져오기  (JSON, JSONL, CSV)': 'Import data (JSON, JSONL, CSV)',
 '파일로 학습시키기': 'Train from file',
 '대화와 학습': 'Chat and training',
 '마지막 대화 저장': 'Save last exchange',
 '현재 채팅 전체를 데이터로 저장': 'Save this chat to data',
 '저장된 데이터로 학습': 'Train saved data',
 '전체 데이터  (JSON)': 'All data (JSON)',
 '학습한 모델  (GGUF)': 'Trained model (GGUF)',
 '이미지': 'Image',
 '나': 'You',
 '같은 모델에 속한 버전을 선택하세요.': 'Choose formats of the same model.',
 '계산 중': 'Estimating',
 '다시 계산 중': 'Recalculating',
 ' 시간 초과. 설치에서 로그를 확인하세요.\n로그: ': ' timed out. See Setup.\nLog: ',
 ' 실패 (종료 코드 ': ' failed (exit code ',
 '\n로그: ': '\nLog: ',
 '지원하는 학습용 모델을 선택하세요.': 'Select a supported model.',
 '모델 가중치 및 토크나이저': 'Model weights and tokenizer',
 ' 학습 파일이 이미 있습니다.': ' files already installed.',
 ' 학습 파일 목록 확인 중': ' file list',
 ' 저장소에서 학습용 설정과 Safetensors를 찾을 수 없습니다.': ' is missing configuration or weights.',
 ' 학습 파일 · ': ' files · ',
 ' 다운로드 파일 크기가 맞지 않습니다.': ' file size mismatch.',
 ' 학습 파일 준비 완료': ' training files ready',
 '작업이 진행 중입니다.': 'A task is running.',
 '작업 시작': 'Starting',
 '완료': 'Done',
 '오류: ': 'Error: ',
 '다운로드가 중단되었습니다.': 'Download interrupted.',
 'llama.cpp 다운로드 중': 'Downloading llama.cpp',
 'CUDA 12 x64 배포를 찾지 못했습니다. 기존 runtime을 사용하세요.': 'CUDA 12 x64 build unavailable.',
 '실행 파일': 'Runtime',
 'CUDA 실행 라이브러리': 'CUDA libraries',
 'GGUF 패키지 다운로드가 불완전합니다.': 'Incomplete GGUF package.',
 '실행 파일 검사 및 압축 해제': 'Checking and extracting runtime',
 '손상된 GGUF 패키지 항목: ': 'Damaged archive entry: ',
 '실행 파일 준비': 'Preparing runtime',
 'CUDA 실행 파일 일부가 배포 ZIP에 없습니다.': 'Missing CUDA binaries.',
 'GGUF 실행 환경 준비 완료': 'GGUF runtime ready',
 ' 다운로드 중': ' download',
 ' 파일이 GGUF 형식이 아닙니다.': ' is not a GGUF file.',
 '모델 파일 준비': 'Preparing models',
 '모델 ': 'Models: ',
 '개 다운로드 완료 · 기존 파일 ': ' downloaded · Skipped ',
 '개 건너뜀': ' existing',
 '설치에서 4비트 학습 환경를 다운로드하세요.': 'Download the training environment in Setup.',
 '4비트 학습 환경 및 CUDA 확인 중': 'Checking CUDA and training environment',
 '선택한 학습 환경이 이미 준비되어 있습니다.': 'Environment ready.',
 'NVIDIA GPU를 확인하지 못했습니다. NVIDIA 드라이버 설치 상태를 확인하세요.': 'Check the NVIDIA GPU and driver.',
 'Python 가상 환경 준비': 'Preparing Python environment',
 'CUDA 4비트 학습 환경 설치': 'Installing CUDA training environment',
 '단계 · ': ' · ',
 '4비트 학습 환경 설치 및 CUDA 확인 완료': 'CUDA and training environment ready',
 '지원하는 4비트 학습 방식을 선택하세요.': 'Select a supported training method.',
 '학습 데이터가 없습니다.': 'No training data.',
 '설치에서 ': 'Download ',
 ' 학습용 파일을 다운로드하세요.': ' training files in Setup.',
 ' 추가 학습 중': ' training',
 '학습 결과 어댑터를 찾을 수 없습니다.': 'Missing trained adapter.',
 ' 추가 학습 완료': ' training complete',
 '질문·답변 데이터가 없습니다.': 'No question and answer pairs.',
 '번째 항목은 객체여야 합니다.': ' must be an object.',
 '번째 항목에 비어 있지 않은 question/answer (또는 질문/답변)가 필요합니다.': ' must have nonempty question and answer fields.',
 '설치에서 Unsloth 4비트 가속 환경을 준비하세요.': 'Install Unsloth in Setup.',
 'Unsloth의 4비트 로딩을 확인하지 못했습니다.': 'Could not verify 4-bit loading.',
 '기존 LoRA 어댑터를 불러왔습니다.': 'Loaded existing LoRA adapter.',
 '이 모델에서 학습할 언어 어텐션 층을 찾지 못했습니다.': 'No supported attention layers.',
 '4비트 학습에는 CUDA 지원 GPU가 필요합니다.': '4-bit training requires a CUDA GPU.',
 '저장된 모델 가중치가 bitsandbytes 4비트 형식이 아닙니다.': 'Weights are not bitsandbytes 4-bit.',
 '4비트 로딩을 확인하지 못했습니다. 학습을 시작하지 않았습니다.': 'Could not verify 4-bit loading. Training stopped.',
 '학습 데이터가 비어 있습니다.': 'Empty training dataset.',
 '4비트 학습 · ': '4-bit training · ',
 '짧은 작업 최적화': 'Short job',
 '일반 메모리 절약 모드': 'Memory saving',
 '4비트 모델 로딩': 'Loading 4-bit model',
 '학습 모델 재사용': 'Reusing model',
 '모델 준비 · ': 'Model setup · ',
 '초': 's',
 '학습 가능한 LoRA 어댑터가 없습니다.': 'No trainable adapter.',
 '학습 모델의 패딩 토큰을 찾을 수 없습니다.': 'Missing padding token.',
 '토큰 캐시 확인': 'Checking token cache',
 '토큰 캐시 적중 ': 'Cache hits ',
 '토큰화': 'Tokenizing',
 '토큰 캐싱': 'Caching tokens',
 '건 · 미니배치 ': ' pairs · Batch ',
 ' · 누적 ': ' · Accumulation ',
 '추가 학습': 'Training',
 '학습 준비': 'Preparing training',
 '긴 대화 ': 'Long conversations: ',
 '개는 답변 쪽 마지막 512토큰만 사용합니다.': ' truncated to the last 512 tokens.',
 '실제 학습 · ': 'Training · ',
 '어댑터 저장': 'Saving adapter',
 'PyTorch VRAM · 현재 ': 'PyTorch VRAM · Current ',
 ' MiB · 최대 ': ' MiB · Peak ',
 '학습한 LoRA 어댑터를 저장했습니다.': 'LoRA adapter saved.',
 '기존 방식의 GGUF 내보내기에만 Unsloth가 필요합니다. 4비트 학습에는 필요하지 않습니다.': 'GGUF export requires Unsloth.',
 '선택한 모델의 학습된 어댑터가 없습니다.': 'No trained adapter.',
 '빈 출력 폴더가 필요합니다.': 'Output folder required.',
 'GGUF 출력 파일을 찾을 수 없습니다.': 'GGUF file missing.',
 '전체': 'All',
 '대화': 'Chat',
 '코딩': 'Coding',
 '추론': 'Reasoning',
 '범용': 'General',
 '실측 필요': 'Measurement needed',
 '채팅 이름 변경': 'Rename chat',
 '채팅 이름': 'Chat title',
 '채팅 검색': 'Search chats',
 '이름 변경': 'Rename',
 '학습 기록 참고': 'Used training history',
 '기본 프로필': 'Default profile'}
EN.update({"웹 검색":"Web","문서":"Docs","AI 설정":"AI settings","검색":"Find","학습 버전":"Versions","중지됨":"Stopped",
           "★ 즐겨찾기":"★ Favorites","데이터 검사":"Check data","설치 파일 검사":"Verify installation",
           "업데이트 확인":"Check for updates","문서로 데이터 생성":"Generate from files"})

EN.update({"홈":"Home","설정":"Settings","모델 비교":"Compare","최근 채팅":"Recent chats","원본 연결":"Link weights",
           "전체 크기":"Total size","설치된 모델":"Installed","파일 위치":"Location","추가 학습":"Train",
           "복사":"Copy","다운로드":"Downloads","검색":"Find","학습 가중치":"Training"})

EN.update({"URL 추가":"Add URL","읽는 중":"Loading"})


def caption(ko,en):
    # Static controls are translated again when the user changes the UI language.
    EN[ko]=en
    return tr(ko)


EN.update({"글쓰기":"Writing"})

EN["검색 결과가 없습니다."]="No matches."

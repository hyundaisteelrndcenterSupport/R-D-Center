1. 이 폴더의 파일을 C:\SafetyQuest에 풉니다.
2. 회사에서 해당 응답의 저장 및 Fiddler Classic 사용자 규칙 사용이 허용된 환경에서
   Rules > Customize Rules 메뉴를 엽니다. 기존 규칙을 백업한 후
   기존 OnBeforeResponse 함수의 여는 중괄호 바로 다음 줄에
   Fiddler_Classic_Rule.txt의 내용을 붙여 넣고 저장합니다.
   기존 함수나 다른 규칙은 덮어쓰지 않습니다. 규칙 파일의 언어는 JScript.NET 기준입니다.
3. 기존처럼 업무 화면에서 조회합니다. 성공하면 incoming 폴더에 새 XML이 생깁니다.
   요청·쿠키 헤더는 저장하지 않습니다. 응답 본문에는 업무 데이터가 포함됩니다.
4. 날짜별 정리와 중복 방지를 원하면 CMD에서 다음을 실행합니다.
   cd /d C:\SafetyQuest
   python Save_XML.py
   archive에는 응답의 ErrorCode와 ds_List만 보관합니다.
   incoming 원본은 별도로 남으므로 회사 보관 기준에 따라 정리하세요.
5. Fiddler 대신 공유폴더에서 XML을 제공받는 경우에는 다음과 같이 실행합니다.
   python Save_XML.py --inbox "공유폴더 경로"
6. 이 프로그램은 저장만 담당합니다. 자동 조회나 SQLite 적재는 수행하지 않습니다.
   당월 결과는 기존 Monthly_Collector.py --file 명령에 전달할 수 있습니다.

#!/usr/bin/env python3
"""Generate Disk Usage Cleaner usage guide PPT file."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor

OUTPUT_PATH = "disk_cleaner_guide.pptx"

# Default color scheme
TITLE_COLOR = RGBColor(0x1F, 0x49, 0x7D)  # Dark blue
SUBTITLE_COLOR = RGBColor(0x4A, 0x4A, 0x4A)  # Dark gray
ACCENT_COLOR = RGBColor(0x2E, 0x74, 0xB5)  # Medium blue
BODY_COLOR = RGBColor(0x33, 0x33, 0x33)  # Near black


def add_title_slide(prs):
    """Slide 1: Cover page."""
    slide = prs.slides.add_slide(prs.slide_layouts[0])  # Title Slide
    title = slide.shapes.title
    subtitle = slide.placeholders[1]

    title.text = "Disk Usage Cleaner\n사용 가이드"
    subtitle.text = "빌드 폴더 디스크 사용량 분석 및 정리 도구"

    for para in title.text_frame.paragraphs:
        para.font.size = Pt(36)
        para.font.color.rgb = TITLE_COLOR
        para.font.bold = True

    for para in subtitle.text_frame.paragraphs:
        para.font.size = Pt(18)
        para.font.color.rgb = SUBTITLE_COLOR


def add_content_slide(prs, title_text, bullets, notes=None):
    """Add a slide with title and bullet points."""
    slide = prs.slides.add_slide(prs.slide_layouts[1])  # Title and Content
    title = slide.shapes.title
    title.text = title_text
    for para in title.text_frame.paragraphs:
        para.font.size = Pt(28)
        para.font.color.rgb = TITLE_COLOR
        para.font.bold = True

    body = slide.placeholders[1]
    tf = body.text_frame
    tf.clear()

    for i, (text, level) in enumerate(bullets):
        if i == 0:
            para = tf.paragraphs[0]
        else:
            para = tf.add_paragraph()
        para.text = text
        para.level = level
        para.font.size = Pt(18 - level * 2)
        para.font.color.rgb = BODY_COLOR
        para.space_after = Pt(6)

    if notes:
        slide.notes_slide.notes_text_frame.text = notes

    return slide


def add_table_slide(prs, title_text, headers, rows):
    """Add a slide with a table."""
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # Blank
    # Title
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    tf = txBox.text_frame
    para = tf.paragraphs[0]
    para.text = title_text
    para.font.size = Pt(28)
    para.font.color.rgb = TITLE_COLOR
    para.font.bold = True

    # Table
    num_rows = len(rows) + 1
    num_cols = len(headers)
    table_shape = slide.shapes.add_table(
        num_rows, num_cols,
        Inches(0.5), Inches(1.3), Inches(9), Inches(0.4 * num_rows + 0.4)
    )
    table = table_shape.table

    # Header row
    for j, header in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = header
        for para in cell.text_frame.paragraphs:
            para.font.size = Pt(14)
            para.font.bold = True
            para.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            para.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = ACCENT_COLOR

    # Data rows
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.cell(i + 1, j)
            cell.text = val
            for para in cell.text_frame.paragraphs:
                para.font.size = Pt(13)
                para.font.color.rgb = BODY_COLOR
            if i % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0xE8, 0xF0, 0xFE)

    return slide


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Cover
    add_title_slide(prs)

    # Slide 2: Overview
    add_content_slide(prs, "개요", [
        ("Disk Usage Cleaner란?", 0),
        ("빌드/프로젝트 폴더의 디스크 사용량을 확장자별로 분석하는 GUI 도구", 1),
        ("불필요한 파일을 패턴 기반으로 일괄 삭제하여 디스크 공간 확보", 1),
        ("", 0),
        ("주요 기능", 0),
        ("확장자별 파일 수 및 크기 분석 (크기순 자동 정렬)", 1),
        ("유연한 패턴 기반 삭제 (*.dbc, doc\\*.html 등)", 1),
        ("삭제 전 Preview 기능으로 안전한 삭제", 1),
        ("패턴 프리셋 저장/불러오기 (다음 실행 시 유지)", 1),
        ("삭제 결과 요약 (확보된 용량, 확장자별 내역)", 1),
    ])

    # Slide 3: Installation & Run
    add_content_slide(prs, "설치 및 실행", [
        ("필요 환경", 0),
        ("Python 3.6 이상", 1),
        ("tkinter (Python 기본 포함)", 1),
        ("", 0),
        ("실행 방법", 0),
        ("터미널/명령 프롬프트에서:", 1),
        ("python disk_cleaner.py", 2),
        ("또는 파일 탐색기에서 disk_cleaner.py 더블 클릭", 1),
        ("", 0),
        ("추가 설치 불필요 - 외부 라이브러리 의존성 없음", 0),
    ])

    # Slide 4: Step 1 - Folder selection & Scan
    add_content_slide(prs, "Step 1: 폴더 선택 및 스캔", [
        ("1. Browse... 버튼 클릭 → 분석할 루트 폴더 선택", 0),
        ("또는 경로 입력란에 직접 경로를 입력", 1),
        ("", 0),
        ("2. Scan 버튼 클릭 → 스캔 시작", 0),
        ("하단 진행률 바에서 진행 상황 확인 가능", 1),
        ("스캔 중 파일 수 카운트 표시 (예: Scanning... 1,500/10,000)", 1),
        ("", 0),
        ("3. 스캔 완료 시 확장자별 통계 테이블 자동 표시", 0),
        ("마지막 사용 폴더는 자동 저장되어 다음 실행 시 복원됨", 1),
    ])

    # Slide 5: Step 2 - Analysis results
    add_content_slide(prs, "Step 2: 분석 결과 확인", [
        ("테이블 구성", 0),
        ("Extension: 파일 확장자 (.docx, .eapx, .dbc 등)", 1),
        ("Files: 해당 확장자의 파일 수", 1),
        ("Total Size: 해당 확장자의 총 크기", 1),
        ("", 0),
        ("정렬 기능", 0),
        ("컬럼 헤더 클릭 시 오름차순/내림차순 토글", 1),
        ("기본: 크기 내림차순 (가장 큰 것이 맨 위)", 1),
        ("", 0),
        ("하단 요약: 전체 파일 수 및 총 크기 표시", 0),
    ])

    # Slide 6: Step 3 - Pattern input
    add_content_slide(prs, "Step 3: 삭제 패턴 입력", [
        ("패턴 문법", 0),
        ("*  : 모든 문자 매칭 (경로 구분자 제외)", 1),
        ("?  : 단일 문자 매칭", 1),
        ("[abc] : 괄호 안의 문자 중 하나 매칭", 1),
        ("", 0),
        ("패턴 종류", 0),
        ("파일명 패턴: *.dbc → 모든 .dbc 파일 삭제", 1),
        ("경로 패턴: doc\\*.dbc → doc로 시작하는 폴더의 .dbc 파일", 1),
        ("경로 패턴: qc\\*\\*.html → qc 하위의 모든 .html 파일", 1),
        ("", 0),
        ("여러 패턴 동시 사용: 세미콜론(;)으로 구분", 0),
        ("예: *.dbc; *.eapx; doc\\*.html", 1),
    ])

    # Slide 7: Step 4 - Preview & Delete
    add_content_slide(prs, "Step 4: Preview & 삭제 실행", [
        ("1. Preview 버튼 (권장)", 0),
        ("삭제 대상 파일 목록과 총 크기를 미리 확인", 1),
        ("확장자별 삭제 예정 내역 표시", 1),
        ("", 0),
        ("2. Delete Matching 버튼", 0),
        ("확인 다이얼로그 표시 (파일 수, 크기, 패턴 표시)", 1),
        ("'예' 선택 시 삭제 실행, 진행률 바로 진행 상황 확인", 1),
        ("", 0),
        ("3. 삭제 완료 후", 0),
        ("결과 요약: 삭제된 파일 수, 확보된 용량, 확장자별 내역", 1),
        ("자동 재스캔으로 변경된 디스크 사용량 즉시 확인", 1),
    ])

    # Slide 8: Pattern examples table
    add_table_slide(prs, "패턴 예시 모음", [
        "패턴", "설명", "예시 매칭 파일"
    ], [
        ["*.dbc", "모든 .dbc 파일", "data.dbc, test.dbc"],
        ["*.docx", "모든 Word 파일", "report.docx, spec.docx"],
        ["*.eapx", "모든 EA 프로젝트 파일", "model.eapx"],
        ["*.html", "모든 HTML 파일", "index.html, report.html"],
        ["doc\\*.dbc", "doc 폴더 하위의 .dbc 파일", "doc\\data.dbc"],
        ["qc\\*\\*.html", "qc 하위 모든 폴더의 HTML", "qc\\test\\report.html"],
        ["*.dbc; *.eapx", ".dbc와 .eapx 동시 삭제", "data.dbc, model.eapx"],
        ["*\\backup\\*.*", "backup 폴더의 모든 파일", "src\\backup\\old.zip"],
    ])

    # Slide 9: Cautions
    add_content_slide(prs, "주의사항", [
        ("삭제 전 반드시 확인", 0),
        ("삭제된 파일은 복구할 수 없습니다 (휴지통 거치지 않음)", 1),
        ("중요한 파일은 반드시 백업 후 사용하세요", 1),
        ("Preview 기능을 활용하여 삭제 대상을 먼저 확인하세요", 1),
        ("", 0),
        ("패턴 프리셋 활용", 0),
        ("자주 사용하는 패턴은 Save Preset으로 저장하세요", 1),
        ("저장된 프리셋은 프로그램 재시작 후에도 유지됩니다", 1),
        ("설정 파일 위치: ~/.disk_cleaner_config.json", 1),
        ("", 0),
        ("권한 오류", 0),
        ("읽기/삭제 권한이 없는 파일은 자동으로 건너뜁니다", 1),
        ("삭제 실패 파일 수는 결과 요약에 표시됩니다", 1),
    ])

    prs.save(OUTPUT_PATH)
    print(f"PPT 생성 완료: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

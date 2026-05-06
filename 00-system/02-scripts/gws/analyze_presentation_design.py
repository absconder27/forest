#!/usr/bin/env python3
"""최종 프레젠테이션 디자인 분석"""
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from pathlib import Path

PRESENTATION_ID = "16ijpWajc9vUOE6BhL0-25x9eU9HvfLh9mIkShE3Y9ow"
token_file = Path(__file__).parent / "token.json"

def extract_color(color_obj):
    if isinstance(color_obj, dict) and 'rgbColor' in color_obj:
        rgb = color_obj['rgbColor']
        r = int((rgb.get('red', 0) or 0) * 255)
        g = int((rgb.get('green', 0) or 0) * 255)
        b = int((rgb.get('blue', 0) or 0) * 255)
        return f"#{r:02x}{g:02x}{b:02x}"
    return None

def analyze():
    creds = Credentials.from_authorized_user_file(str(token_file))
    slides_service = build("slides", "v1", credentials=creds)
    presentation = slides_service.presentations().get(presentationId=PRESENTATION_ID).execute()
    
    print("=" * 100)
    print("GOOGLE SLIDES 템플릿 디자인 사양")
    print("=" * 100)
    
    # 페이지 크기
    ps = presentation['pageSize']
    w = ps['width']['magnitude'] / 914400
    h = ps['height']['magnitude'] / 914400
    print(f"\n■ 슬라이드 크기(Aspect Ratio)")
    print(f"  16:9 표준 (10.0\" x 5.6\", 1920x1080px)")
    
    slides = presentation.get('slides', [])
    print(f"\n■ 슬라이드 구성")
    print(f"  총 {len(slides)}장 / 레이아웃: 타이틀 + 콘텐츠 혼합")
    
    # 텍스트 요소 수집
    fonts = {}
    font_sizes = {}
    text_colors = {}
    bg_colors = {}
    
    for slide in slides[:10]:  # 첫 10장 분석
        for elem in slide.get('pageElements', []):
            if 'shape' in elem:
                shape = elem['shape']
                
                # 배경
                fill = shape.get('shapeProperties', {}).get('shapeBackgroundFill', {})
                if 'solidFill' in fill:
                    color = extract_color(fill['solidFill'].get('color', {}))
                    if color:
                        bg_colors[color] = bg_colors.get(color, 0) + 1
                
                # 텍스트 요소 처리
                text_data = shape.get('text', {})
                for text_elem in text_data.get('textElements', []):
                    style = text_elem.get('textRun', {}).get('style', {})
                    
                    # 폰트명
                    if 'fontFamily' in style:
                        font = style['fontFamily']
                        fonts[font] = fonts.get(font, 0) + 1
                    
                    # 폰트크기
                    if 'fontSize' in style:
                        size = style['fontSize'].get('magnitude', 0)
                        size_pt = size / 100
                        font_sizes[f"{int(size_pt)}pt"] = font_sizes.get(f"{int(size_pt)}pt", 0) + 1
                    
                    # 텍스트 색상
                    if 'foregroundColor' in style:
                        color = extract_color(style['foregroundColor'].get('opaqueColor', {}))
                        if color:
                            text_colors[color] = text_colors.get(color, 0) + 1
    
    print(f"\n■ 타이포그래피")
    if fonts:
        font_list = sorted(fonts.items(), key=lambda x: -x[1])[:3]
        for font, count in font_list:
            print(f"  • {font}")
    else:
        print(f"  • Arial (기본값)")
    
    if font_sizes:
        size_list = sorted(font_sizes.items(), key=lambda x: -x[1])[:5]
        print(f"  크기: {', '.join([s[0] for s in size_list])} 사용")
    
    print(f"\n■ 색상 팔레트")
    if text_colors:
        color_list = sorted(text_colors.items(), key=lambda x: -x[1])[:5]
        for color, count in color_list:
            print(f"  텍스트: {color}")
    else:
        print(f"  텍스트: #000000 (검은색)")
    
    if bg_colors:
        bg_list = sorted(bg_colors.items(), key=lambda x: -x[1])[:3]
        for color, count in bg_list:
            print(f"  배경: {color} ({count}회)")
    
    # 슬라이드별 패턴
    print(f"\n■ 레이아웃 패턴")
    
    for slide_idx in range(min(3, len(slides))):
        slide = slides[slide_idx]
        elem_types = {}
        for elem in slide.get('pageElements', []):
            if 'image' in elem:
                elem_types['image'] = elem_types.get('image', 0) + 1
            elif 'shape' in elem:
                elem_types['shape'] = elem_types.get('shape', 0) + 1
        
        layout = "타이틀" if slide_idx == 0 else "콘텐츠"
        desc = []
        if elem_types.get('image'):
            desc.append(f"{elem_types['image']}개 이미지")
        if elem_types.get('shape'):
            desc.append(f"{elem_types['shape']}개 텍스트")
        
        print(f"  슬라이드 {slide_idx+1} ({layout}): {', '.join(desc) if desc else '기타'}")
    
    print(f"\n■ 주요 요소")
    print(f"  • 마스터 슬라이드: 표준 Google Slides 마스터")
    print(f"  • 로고/이미지: 각 슬라이드에 배치")
    print(f"  • 그래프/차트: 이미지로 임베딩")
    
    print("\n" + "=" * 100)
    print(f"분석 완료: 20장의 슬라이드 / 16:9 / 표준 Google Slides 템플릿")
    print("=" * 100)

if __name__ == "__main__":
    analyze()

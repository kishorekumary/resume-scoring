import pdfplumber
from pathlib import Path
# Simple, explainable appearance score 0–100
# Heuristics:
# - pages <= 2 (good), > 2 penalty
# - text density: target 500–900 words/page
# - image count: penalize > 0 (photo/icons), small penalty
# - whitespace ratio: favor 20%–45% whitespace
# - section keywords presence: Education, Experience, Skills, Projects (bonus)
SECTION_KEYWORDS = ["education", "experience", "skills", "projects", "summary",
"certifications"]
def clamp(x, lo, hi):
    return max(lo, min(hi, x))
def score_pdf(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    with pdfplumber.open(p) as pdf:
        pages = len(pdf.pages)
        words_total = 0
        images_total = 0
        white_ratios = []
        text_all = []
        for page in pdf.pages:
            words = page.extract_words() or []
            words_total += len(words)
            images_total += len(page.images or [])
            # crude whitespace: 1 - (text area / page area)
            page_area = page.width * page.height if page.width and page.height else 1
            char_boxes = page.chars or []
            text_area = sum((c.get("size", 10) * c.get("width", 0.5)) for c in
            char_boxes)
            white = 1.0 - clamp(text_area / page_area, 0, 1)
            white_ratios.append(white)
            text_all.append(" ".join(w.get("text", "") for w in words))
    # components
    # 1) Page count (<=2 is ideal)
        if pages <= 2:
            page_score = 1.0
        elif pages == 3:
            page_score = 0.7
        else:
            page_score = 0.4
        # 2) Density (words per page)
        wpp = (words_total / pages) if pages else words_total
        # 500–900 words/page is ideal
        if wpp <= 200:
         density_score = 0.3
        elif wpp <= 500:
            density_score = 0.8
        elif wpp <= 900:
            density_score = 1.0
        elif wpp <= 1200:
            density_score = 0.7
        else:
            density_score = 0.4
        # 3) Images penalty
        if images_total == 0:
            image_score = 1.0
        elif images_total == 1:
            image_score = 0.85  
        elif images_total <= 3:
            image_score = 0.7
        else:
            image_score = 0.4
        # 4) Whitespace
        avg_white = sum(white_ratios)/len(white_ratios) if white_ratios else 0.3
        # ideal 0.20–0.45
        if avg_white < 0.10:
            white_score = 0.4
        elif avg_white < 0.20:
            white_score = 0.7
        elif avg_white <= 0.45:
            white_score = 1.0
        elif avg_white <= 0.65:
            white_score = 0.75
        else:
            white_score = 0.5
        # 5) Sections
        text_concat = (" ".join(text_all)).lower()
        sections_hit = sum(1 for k in SECTION_KEYWORDS if k in text_concat)
        section_score = clamp(sections_hit / 4.0, 0, 1) # credit up to 4 hits
        # Weighted sum
        score = (
        0.25 * page_score +
        0.25 * density_score +
        0.15 * image_score +
        0.20 * white_score +
        0.15 * section_score
        ) * 100
        breakdown = {
            "pages": pages,
            "words_total": words_total,
            "images_total": images_total,
            "avg_whitespace_ratio": round(avg_white, 3),
            "sections_detected": sections_hit,
            "component_scores": {
            "page_score": round(page_score, 3),
            "density_score": round(density_score, 3),
            "image_score": round(image_score, 3),
            "whitespace_score": round(white_score, 3),
            "section_score": round(section_score, 3),
        }
    }
    return {"score": round(score, 1), "breakdown": breakdown}
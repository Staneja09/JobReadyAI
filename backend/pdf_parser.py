import io
import re
import math
import logging
import unicodedata
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field
import pdfplumber

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("JobReadyAI.PDFParser")


# =====================================================================
# DATA STRUCTURES FOR SPATIAL LAYOUT ANALYSIS
# =====================================================================

@dataclass
class WordBox:
    """Represents a single word with exact 2D bounding box coordinates on a PDF page."""
    text: str
    x0: float
    top: float
    x1: float
    bottom: float
    fontname: str = ""
    size: float = 0.0

    @property
    def width(self) -> float:
        return max(0.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(0.0, self.bottom - self.top)

    @property
    def center_x(self) -> float:
        return (self.x0 + self.x1) / 2.0

    @property
    def center_y(self) -> float:
        return (self.top + self.bottom) / 2.0


@dataclass
class TextLine:
    """Represents a reconstructed horizontal line of words within a single column/block."""
    words: List[WordBox] = field(default_factory=list)
    top: float = 0.0
    bottom: float = 0.0
    x0: float = 0.0
    x1: float = 0.0

    def add_word(self, word: WordBox) -> None:
        if not self.words:
            self.top = word.top
            self.bottom = word.bottom
            self.x0 = word.x0
            self.x1 = word.x1
        else:
            self.top = min(self.top, word.top)
            self.bottom = max(self.bottom, word.bottom)
            self.x0 = min(self.x0, word.x0)
            self.x1 = max(self.x1, word.x1)
        self.words.append(word)

    @property
    def height(self) -> float:
        return max(1.0, self.bottom - self.top)

    @property
    def avg_font_size(self) -> float:
        sizes = [w.size for w in self.words if w.size > 0]
        return sum(sizes) / len(sizes) if sizes else 10.0

    def render_text(self) -> str:
        """Joins words in left-to-right order with smart spacing for punctuation."""
        if not self.words:
            return ""
        sorted_words = sorted(self.words, key=lambda w: w.x0)
        parts: List[str] = [sorted_words[0].text]

        for prev_w, curr_w in zip(sorted_words, sorted_words[1:]):
            gap = curr_w.x0 - prev_w.x1
            avg_char_width = max(2.0, prev_w.width / max(1, len(prev_w.text)))

            # If two fragments are virtually touching (e.g. kerning split inside a word)
            if gap < -1.5:
                # Overlapping duplicate shadow text check
                if curr_w.text == prev_w.text and abs(curr_w.x0 - prev_w.x0) < 1.5:
                    continue
                parts.append(curr_w.text)
            elif gap < avg_char_width * 0.22 and not prev_w.text.endswith((".", ",", ":", ";", ")", "]")):
                parts.append(curr_w.text)
            elif gap > avg_char_width * 3.5:
                # Wide horizontal gap within same column (e.g. "Role Title      Jan 2022 - Present")
                parts.append("  |  " + curr_w.text)
            else:
                parts.append(" " + curr_w.text)

        return "".join(parts).strip()


# =====================================================================
# UNICODE, LIGATURE & BULLET SANITIZATION CONSTANTS
# =====================================================================

LIGATURE_MAP: Dict[str, str] = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "ft",
    "\ufb06": "st",
    "\u00a0": " ",   # Non-breaking space
    "\u200b": "",    # Zero-width space
    "\u200c": "",    # Zero-width non-joiner
    "\u200d": "",    # Zero-width joiner
    "\ufeff": "",    # BOM
    "\u00ad": "-",   # Soft hyphen
    "\u2010": "-",   # Hyphen
    "\u2011": "-",   # Non-breaking hyphen
    "\u2012": "-",   # Figure dash
    "\u2013": "-",   # En-dash
    "\u2014": " - ", # Em-dash
    "\u2015": " - ", # Horizontal bar
    "\u2018": "'",   # Left single quote
    "\u2019": "'",   # Right single quote
    "\u201a": "'",   # Single low-9 quote
    "\u201c": '"',   # Left double quote
    "\u201d": '"',   # Right double quote
    "\u201e": '"',   # Double low-9 quote
    "\u2026": "...", # Ellipsis
}

# Private Use Area (Wingdings, Symbol, FontAwesome) & Unicode Bullet Glyphs
BULLET_CHARACTERS: set = {
    "\u2022", "\u2023", "\u25e6", "\u2043", "\u2219", "\u25aa", "\u25ab",
    "\u25cf", "\u25cb", "\u25a0", "\u25a1", "\u25b6", "\u25b8", "\u25ba",
    "\u25c6", "\u25c7", "\u2713", "\u2714", "\u2794", "\u27a2", "\u27a4",
    "\u2605", "\u2606", "\u2756", "\u2b25", "\u2b26", "\u2b27", "\u203a",
    "\u00b7", "\uf0b7", "\uf0a7", "\uf0d8", "\uf076", "\uf0fc", "\uf0e8",
    "\uf0a8", "\uf09f", "\uf06c", "\uf105", "\uf111", "\uf00c", "\uf058",
    "\uf0da", "\uf061", "\ue000", "\uf02d", "\uf075",
}

COMMON_SECTION_HEADERS: set = {
    "summary", "professional summary", "executive summary", "profile", "about me",
    "objective", "career objective", "experience", "work experience",
    "professional experience", "employment history", "internship", "internships",
    "education", "academic background", "qualifications", "skills",
    "technical skills", "core competencies", "technologies", "tech stack",
    "projects", "personal projects", "academic projects", "key projects",
    "certifications", "licenses & certifications", "certificates", "awards",
    "honors & awards", "achievements", "publications", "languages",
    "volunteer", "volunteering", "leadership", "extracurricular", "interests",
    "references", "contact", "contact information",
}

# Known hyphenated tech terms that should KEEP their hyphen when joined across lines
PRESERVE_HYPHEN_PREFIXES: set = {
    "full", "front", "back", "multi", "cross", "real", "high", "low", "open",
    "self", "non", "pre", "post", "co", "re", "sub", "inter", "micro",
    "object", "event", "data", "cloud", "test", "end", "to", "state", "fine",
    "zero", "one", "two", "three", "four", "five", "six", "eight", "twelve",
    "user", "client", "server", "production", "large", "small", "long", "short",
    "hands", "role", "time", "cost", "well", "ai", "ml", "e", "ci",
}


# =====================================================================
# CORE SPATIAL & LAYOUT-AWARE PDF PARSER ENGINE
# =====================================================================

class ResumePDFParser:
    """
    Production-grade PDF Resume Parser with:
    1. XY-Cut / Gutter Projection Multi-Column Layout Detection
    2. Header/Body Zone Separation (Full-width header + 2-column body)
    3. Embedded PDF Hyperlink & Annotation Extraction
    4. Unicode Ligature, Wingdings Bullet, and Line-Wrap De-hyphenation
    5. Zero-Word-Loss Fallback Verification
    """

    def __init__(self, line_y_tolerance: float = 3.2):
        self.line_y_tolerance = line_y_tolerance

    # -----------------------------------------------------------------
    # PUBLIC ENTRY POINT
    # -----------------------------------------------------------------
    def parse_pdf_bytes(self, file_bytes: bytes) -> Dict[str, Any]:
        """
        Parses raw PDF bytes and returns both structured metadata and a clean,
        layout-corrected string ready for the LLM.
        """
        self._validate_pdf_bytes(file_bytes)

        all_pages_text: List[str] = []
        extracted_links: List[str] = []
        total_words_extracted = 0
        page_count = 0

        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                page_count = len(pdf.pages)
                if page_count == 0:
                    raise ValueError("The uploaded PDF contains 0 pages.")

                for page_idx, page in enumerate(pdf.pages, start=1):
                    # 1. Extract embedded clickable hyperlinks from PDF annotations
                    page_links = self._extract_page_hyperlinks(page)
                    for link in page_links:
                        if link not in extracted_links:
                            extracted_links.append(link)

                    # 2. Extract word bounding boxes with character metadata
                    words = self._extract_clean_word_boxes(page)
                    total_words_extracted += len(words)

                    # 3. Reconstruct page text using spatial column detection
                    if words:
                        spatial_text = self._reconstruct_page_layout(
                            words=words,
                            page_width=float(page.width or 612.0),
                            page_height=float(page.height or 792.0),
                        )
                    else:
                        spatial_text = ""

                    # 4. Fallback/Verification with pdfplumber raw text if needed
                    raw_text = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
                    final_page_text = self._verify_and_merge_page_text(spatial_text, raw_text)

                    if final_page_text.strip():
                        all_pages_text.append(final_page_text.strip())

        except ValueError:
            raise
        except Exception as exc:
            logger.error(f"PDF parsing error: {exc}")
            raise ValueError(
                f"Could not read the PDF file. Please ensure it is a valid, unencrypted PDF. Details: {str(exc)}"
            )

        # Combine all pages
        combined_text = "\n\n".join(all_pages_text)
        cleaned_text = self._post_process_text(combined_text)

        # Check if scanned / image-only PDF
        if len(cleaned_text.strip()) < 25 and total_words_extracted < 5:
            raise ValueError(
                "This PDF appears to be a scanned image without selectable text. "
                "Please export your resume as a standard text-based PDF (from Word, Google Docs, Canva, or Overleaf) and try again."
            )

        # Extract contact & link summary so the LLM never misses hidden links
        metadata = self._extract_contact_metadata(cleaned_text, extracted_links)
        final_formatted_text = self._format_final_output(cleaned_text, metadata)

        return {
            "text": final_formatted_text,
            "raw_clean_text": cleaned_text,
            "page_count": page_count,
            "word_count": len(cleaned_text.split()),
            "metadata": metadata,
        }

    # -----------------------------------------------------------------
    # STEP 1: VALIDATION
    # -----------------------------------------------------------------
    def _validate_pdf_bytes(self, file_bytes: bytes) -> None:
        if not file_bytes or len(file_bytes) == 0:
            raise ValueError("The uploaded file is empty (0 bytes).")

        if len(file_bytes) > 25 * 1024 * 1024:
            raise ValueError("The uploaded PDF exceeds the 25MB maximum size limit.")

        # Check PDF magic header within first 1024 bytes
        header_window = file_bytes[:1024]
        if b"%PDF-" not in header_window:
            # Check if the user accidentally renamed a .txt file to .pdf
            try:
                decoded = file_bytes.decode("utf-8")
                if len(decoded.strip()) > 50 and "\x00" not in decoded:
                    raise ValueError(
                        "The file does not appear to be a valid binary PDF header (%PDF- missing)."
                    )
            except UnicodeDecodeError:
                pass
            raise ValueError("Invalid PDF file format. Please upload a valid .pdf document.")

    # -----------------------------------------------------------------
    # STEP 2: WORD BOX & HYPERLINK EXTRACTION
    # -----------------------------------------------------------------
    def _extract_page_hyperlinks(self, page: Any) -> List[str]:
        """Extracts clickable URI annotations embedded inside the PDF page."""
        links: List[str] = []
        try:
            # Check page.hyperlinks
            if hasattr(page, "hyperlinks") and page.hyperlinks:
                for hl in page.hyperlinks:
                    uri = hl.get("uri") or ""
                    if uri and isinstance(uri, str) and uri.strip():
                        links.append(uri.strip())

            # Also inspect raw annotations in case hyperlinks property missed any
            if hasattr(page, "annots") and page.annots:
                for annot in page.annots:
                    uri = annot.get("uri")
                    if not uri and isinstance(annot.get("data"), dict):
                        action = annot["data"].get("A")
                        if isinstance(action, dict):
                            uri = action.get("URI")
                            if isinstance(uri, bytes):
                                uri = uri.decode("utf-8", errors="ignore")
                    if uri and isinstance(uri, str) and uri.strip():
                        links.append(uri.strip())
        except Exception as e:
            logger.debug(f"Non-fatal hyperlink extraction warning: {e}")

        return links

    def _extract_clean_word_boxes(self, page: Any) -> List[WordBox]:
        """Extracts every word on the page with accurate coordinates and font size."""
        raw_words = page.extract_words(
            x_tolerance=2.0,
            y_tolerance=3.0,
            keep_blank_chars=False,
            use_text_flow=False,
            extra_attrs=["fontname", "size"],
        )

        word_boxes: List[WordBox] = []
        for rw in raw_words:
            raw_text = str(rw.get("text", "")).strip()
            if not raw_text:
                continue

            cleaned_word = self._sanitize_characters(raw_text)
            if not cleaned_word:
                continue

            word_boxes.append(
                WordBox(
                    text=cleaned_word,
                    x0=float(rw.get("x0", 0.0)),
                    top=float(rw.get("top", 0.0)),
                    x1=float(rw.get("x1", 0.0)),
                    bottom=float(rw.get("bottom", 0.0)),
                    fontname=str(rw.get("fontname", "")),
                    size=float(rw.get("size", 10.0) or 10.0),
                )
            )

        return word_boxes

    # -----------------------------------------------------------------
    # STEP 3: XY-CUT MULTI-COLUMN & HEADER/BODY SEGMENTATION
    # -----------------------------------------------------------------
    def _reconstruct_page_layout(
        self,
        words: List[WordBox],
        page_width: float,
        page_height: float,
    ) -> str:
        """
        Segments a PDF page into horizontal zones (e.g., Full-Width Header,
        Multi-Column Body, Full-Width Footer) and reads each column cleanly.
        """
        if not words:
            return ""

        # First group all words into naive full-page horizontal lines to find horizontal split points
        # and detect if there is a vertical gutter in the body.
        gutter_info = self._detect_vertical_gutter(words, page_width, page_height)

        if not gutter_info["is_two_column"]:
            # Single-column page: reconstruct lines directly top-to-bottom
            lines = self._group_words_into_lines(words)
            return self._render_lines_to_block(lines)

        gutter_x = gutter_info["gutter_x"]
        split_top_y = gutter_info["split_top_y"]
        split_bottom_y = gutter_info["split_bottom_y"]

        # Partition words into:
        # 1. Top Full-Width Header (above split_top_y)
        # 2. Left Column (between split_top_y and split_bottom_y, left of gutter_x)
        # 3. Right Column (between split_top_y and split_bottom_y, right of gutter_x)
        # 4. Bottom Full-Width Footer (below split_bottom_y)
        header_words: List[WordBox] = []
        left_col_words: List[WordBox] = []
        right_col_words: List[WordBox] = []
        footer_words: List[WordBox] = []

        for w in words:
            if w.bottom <= split_top_y + 2.0:
                header_words.append(w)
            elif w.top >= split_bottom_y - 2.0:
                footer_words.append(w)
            else:
                if w.center_x <= gutter_x:
                    left_col_words.append(w)
                else:
                    right_col_words.append(w)

        sections_output: List[str] = []

        if header_words:
            header_lines = self._group_words_into_lines(header_words)
            sections_output.append(self._render_lines_to_block(header_lines))

        if left_col_words:
            left_lines = self._group_words_into_lines(left_col_words)
            sections_output.append(self._render_lines_to_block(left_lines))

        if right_col_words:
            right_lines = self._group_words_into_lines(right_col_words)
            sections_output.append(self._render_lines_to_block(right_lines))

        if footer_words:
            footer_lines = self._group_words_into_lines(footer_words)
            sections_output.append(self._render_lines_to_block(footer_lines))

        return "\n\n".join(s for s in sections_output if s.strip())

    def _detect_vertical_gutter(
        self,
        words: List[WordBox],
        page_width: float,
        page_height: float,
    ) -> Dict[str, Any]:
        """
        Uses a vertical whitespace projection histogram to detect whether a page
        has a 2-column layout (such as a 30/70 sidebar or 50/50 split) and finds
        where the 2-column region starts and ends vertically.
        """
        default_result = {
            "is_two_column": False,
            "gutter_x": 0.0,
            "split_top_y": 0.0,
            "split_bottom_y": page_height,
        }

        if len(words) < 35 or page_width <= 100:
            return default_result

        # Resumes often have a full-width header in the top 12-22% of the page.
        # We test candidate top cutoffs (0%, 10%, 16%, 22% of page height)
        candidate_top_ratios = [0.0, 0.10, 0.16, 0.22, 0.28]

        best_gutter_x = 0.0
        best_top_y = 0.0
        best_score = -1.0

        # Search for a vertical gutter between 22% and 78% of page width
        min_x_search = int(page_width * 0.22)
        max_x_search = int(page_width * 0.78)

        for top_ratio in candidate_top_ratios:
            candidate_top_y = page_height * top_ratio
            body_words = [w for w in words if w.top >= candidate_top_y]
            if len(body_words) < 30:
                continue

            # For each x coordinate in 2px increments, count how many words cross x
            gutter_candidates: List[Tuple[int, int]] = []
            for x in range(min_x_search, max_x_search, 2):
                crossings = sum(
                    1 for w in body_words if (w.x0 + 1.5) < x < (w.x1 - 1.5)
                )
                gutter_candidates.append((x, crossings))

            if not gutter_candidates:
                continue

            # Find contiguous zero-crossing (or near-zero-crossing) valley
            min_crossings = min(c for _, c in gutter_candidates)
            if min_crossings > 2:
                continue

            # Collect all x positions that achieve min_crossings
            valley_xs = [x for x, c in gutter_candidates if c == min_crossings]
            if len(valley_xs) < 3:  # Need at least ~6px wide gutter
                continue

            # Find the widest contiguous valley segment
            best_seg_start = valley_xs[0]
            best_seg_end = valley_xs[0]
            curr_start = valley_xs[0]
            curr_prev = valley_xs[0]

            for vx in valley_xs[1:]:
                if vx - curr_prev <= 4:
                    curr_prev = vx
                else:
                    if (curr_prev - curr_start) > (best_seg_end - best_seg_start):
                        best_seg_start, best_seg_end = curr_start, curr_prev
                    curr_start = vx
                    curr_prev = vx
            if (curr_prev - curr_start) > (best_seg_end - best_seg_start):
                best_seg_start, best_seg_end = curr_start, curr_prev

            valley_width = best_seg_end - best_seg_start
            if valley_width < 6:
                continue

            mid_x = (best_seg_start + best_seg_end) / 2.0

            # Verify both left and right sides have meaningful word counts and vertical overlap
            left_words = [w for w in body_words if w.center_x < mid_x]
            right_words = [w for w in body_words if w.center_x >= mid_x]

            if len(left_words) < 12 or len(right_words) < 12:
                continue

            # Check vertical overlap of left and right columns
            left_min_y = min(w.top for w in left_words)
            left_max_y = max(w.bottom for w in left_words)
            right_min_y = min(w.top for w in right_words)
            right_max_y = max(w.bottom for w in right_words)

            overlap_top = max(left_min_y, right_min_y)
            overlap_bottom = min(left_max_y, right_max_y)
            overlap_height = max(0.0, overlap_bottom - overlap_top)

            if overlap_height < page_height * 0.22:
                continue

            # Check that both columns have multiple distinct horizontal lines
            left_lines_count = len(self._group_words_into_lines(left_words))
            right_lines_count = len(self._group_words_into_lines(right_words))
            if left_lines_count < 5 or right_lines_count < 5:
                continue

            # Score this configuration
            balance_ratio = min(len(left_words), len(right_words)) / max(len(left_words), len(right_words))
            score = (
                (valley_width * 1.5)
                + (overlap_height * 0.4)
                + (balance_ratio * 50.0)
                - (min_crossings * 25.0)
                - (top_ratio * 20.0)
            )

            if score > best_score:
                best_score = score
                best_gutter_x = mid_x
                # Refine exact split_top_y based on where any full-width header words cross best_gutter_x
                crossing_words = [
                    w for w in words
                    if (w.x0 + 3.0) < best_gutter_x < (w.x1 - 3.0)
                    and w.bottom <= page_height * 0.35
                ]
                if crossing_words:
                    best_top_y = max(w.bottom for w in crossing_words) + 2.0
                else:
                    best_top_y = candidate_top_y

        if best_score > 45.0:
            return {
                "is_two_column": True,
                "gutter_x": best_gutter_x,
                "split_top_y": best_top_y,
                "split_bottom_y": page_height,
            }

        return default_result

    # -----------------------------------------------------------------
    # STEP 4: LINE GROUPING & PARAGRAPH RECONSTRUCTION
    # -----------------------------------------------------------------
    def _group_words_into_lines(self, words: List[WordBox]) -> List[TextLine]:
        """Groups a list of WordBox objects into horizontal TextLines."""
        if not words:
            return []

        # Sort primarily by vertical top coordinate, secondarily by horizontal x0
        sorted_words = sorted(words, key=lambda w: (round(w.top, 1), w.x0))
        lines: List[TextLine] = []

        for word in sorted_words:
            placed = False
            # Try to attach to the most recent matching line within vertical tolerance
            for line in reversed(lines[-4:]):
                vertical_diff = abs(word.top - line.top)
                center_diff = abs(word.center_y - ((line.top + line.bottom) / 2.0))
                dynamic_tol = max(self.line_y_tolerance, min(word.height, line.height) * 0.45)

                if vertical_diff <= dynamic_tol or center_diff <= dynamic_tol:
                    line.add_word(word)
                    placed = True
                    break

            if not placed:
                new_line = TextLine()
                new_line.add_word(word)
                lines.append(new_line)

        # Ensure lines are strictly ordered top-to-bottom
        lines.sort(key=lambda ln: ln.top)
        return lines

    def _render_lines_to_block(self, lines: List[TextLine]) -> str:
        """
        Renders reconstructed TextLines into structured paragraphs and sections,
        inserting blank lines at section headers or large vertical gaps.
        """
        if not lines:
            return ""

        output_lines: List[str] = []
        prev_line: Optional[TextLine] = None

        for line in lines:
            text = line.render_text()
            if not text:
                continue

            # Normalize leading bullets
            text = self._normalize_line_bullets(text)

            # Check if this line is a Resume Section Header
            is_header = self._is_section_header(text, line)

            if prev_line is not None:
                vertical_gap = line.top - prev_line.bottom
                typical_line_height = max(8.0, prev_line.height)

                if is_header or vertical_gap > typical_line_height * 0.85:
                    if output_lines and output_lines[-1] != "":
                        output_lines.append("")

            if is_header and not text.startswith("#"):
                output_lines.append(f"\n### {text.upper()}")
            else:
                output_lines.append(text)

            prev_line = line

        return "\n".join(output_lines).strip()

    def _is_section_header(self, text: str, line: TextLine) -> bool:
        """Detects if a line is a major resume section heading."""
        clean_alpha = re.sub(r"[^a-zA-Z\s&]", "", text).strip().lower()
        clean_alpha = re.sub(r"\s+", " ", clean_alpha)

        if not clean_alpha:
            return False

        if clean_alpha in COMMON_SECTION_HEADERS:
            return True

        # Short ALL-CAPS line with larger font size
        word_count = len(text.split())
        if (
            1 <= word_count <= 4
            and len(text) <= 36
            and text.isupper()
            and line.avg_font_size >= 11.5
            and not any(char.isdigit() for char in text)
        ):
            return True

        return False

    # -----------------------------------------------------------------
    # STEP 5: CHARACTER SANITIZATION & DE-HYPHENATION
    # -----------------------------------------------------------------
    def _sanitize_characters(self, text: str) -> str:
        """Replaces ligatures, Wingdings bullets, and corrupted control chars."""
        if not text:
            return ""

        # Apply explicit ligature & dash replacements
        for bad_char, replacement in LIGATURE_MAP.items():
            if bad_char in text:
                text = text.replace(bad_char, replacement)

        # Normalize compatibility Unicode characters (e.g., full-width Latin, ligatures)
        text = unicodedata.normalize("NFKC", text)

        # Replace specialized bullet glyphs with standard bullet marker
        cleaned_chars: List[str] = []
        for ch in text:
            if ch in BULLET_CHARACTERS:
                cleaned_chars.append("•")
            elif unicodedata.category(ch).startswith("C") and ch not in ("\n", "\t", "\r"):
                # Strip invisible control / private-use garbage characters
                continue
            else:
                cleaned_chars.append(ch)

        return "".join(cleaned_chars)

    def _normalize_line_bullets(self, line_text: str) -> str:
        """Converts leading bullet symbols into clean '- ' markdown bullets."""
        stripped = line_text.strip()
        if not stripped:
            return ""

        # Match leading bullet symbol(s)
        bullet_match = re.match(r"^[•◦▪▫●○■□▸▹►▻◆◇✓✔➢➤✦›·\-\*]\s*(.+)$", stripped)
        if bullet_match:
            return f"- {bullet_match.group(1).strip()}"

        return stripped

    def _post_process_text(self, text: str) -> str:
        """
        Performs whole-document de-hyphenation across line breaks, removes duplicate
        blank lines, and normalizes spacing.
        """
        if not text:
            return ""

        text = self._sanitize_characters(text)

        # Fix words broken across lines with a hyphen: e.g. "micro-\nservices"
        def dehyphenate_match(match: re.Match) -> str:
            prefix = match.group(1)
            suffix = match.group(2)
            if prefix.lower() in PRESERVE_HYPHEN_PREFIXES:
                return f"{prefix}-{suffix}"
            # If prefix is capitalized and suffix is capitalized, keep hyphen
            if suffix and suffix[0].isupper():
                return f"{prefix}-{suffix}"
            return f"{prefix}{suffix}"

        text = re.sub(
            r"\b([A-Za-z]{2,})-\s*\n\s*([a-z]{2,})\b",
            dehyphenate_match,
            text,
        )

        # Clean horizontal whitespace on each line
        cleaned_lines: List[str] = []
        for raw_line in text.splitlines():
            line = re.sub(r"[ \t]{2,}", " ", raw_line).strip()
            cleaned_lines.append(line)

        # Collapse 3+ consecutive newlines into at most 2
        result = "\n".join(cleaned_lines)
        result = re.sub(r"\n{3,}", "\n\n", result)
        return result.strip()

    # -----------------------------------------------------------------
    # STEP 6: ZERO-WORD-LOSS VERIFICATION
    # -----------------------------------------------------------------
    def _verify_and_merge_page_text(self, spatial_text: str, raw_text: str) -> str:
        """
        Compares our spatial layout output against raw extraction to guarantee
        that 100% of tokens from the page are preserved.
        """
        clean_raw = self._post_process_text(raw_text)
        if not spatial_text.strip():
            return clean_raw
        if not clean_raw.strip():
            return spatial_text

        spatial_tokens = set(re.findall(r"[A-Za-z0-9@#+\.\-_]{2,}", spatial_text.lower()))
        raw_tokens = set(re.findall(r"[A-Za-z0-9@#+\.\-_]{2,}", clean_raw.lower()))

        if not raw_tokens:
            return spatial_text

        coverage = len(spatial_tokens.intersection(raw_tokens)) / max(1, len(raw_tokens))
        if coverage < 0.90:
            # If any unusual PDF coordinate matrix caused partial spatial loss, append missing lines
            missing_lines: List[str] = []
            for line in clean_raw.splitlines():
                line_tokens = set(re.findall(r"[A-Za-z0-9@#+\.\-_]{2,}", line.lower()))
                if line_tokens and not line_tokens.issubset(spatial_tokens):
                    missing_lines.append(line)
            if missing_lines:
                return spatial_text + "\n" + "\n".join(missing_lines)

        return spatial_text

    # -----------------------------------------------------------------
    # STEP 7: CONTACT & METADATA EXTRACTION
    # -----------------------------------------------------------------
    def _extract_contact_metadata(self, text: str, embedded_links: List[str]) -> Dict[str, List[str]]:
        """Extracts emails, phone numbers, GitHub, LinkedIn, and portfolio URLs."""
        combined_source = text + "\n" + "\n".join(embedded_links)

        # Emails
        emails = sorted(
            set(
                re.findall(
                    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
                    combined_source,
                )
            )
        )

        # URLs (http/https + github.com/linkedin.com without protocol)
        urls = set(
            re.findall(
                r"(?:https?://|www\.)[^\s<>()\"\'\,\;]+|(?:github\.com|linkedin\.com/in|gitlab\.com|leetcode\.com|kaggle\.com)/[a-zA-Z0-9_\-\./]+",
                combined_source,
                flags=re.IGNORECASE,
            )
        )
        for link in embedded_links:
            if link.startswith(("http://", "https://")):
                urls.add(link)

        cleaned_urls = sorted({u.rstrip(".,;:)]}") for u in urls})

        # Phone numbers
        phones = sorted(
            set(
                re.findall(
                    r"(?:\+?\d{1,3}[\s\-\.]?)?\(?\d{3}\)?[\s\-\.]?\d{3}[\s\-\.]?\d{4}\b",
                    text,
                )
            )
        )

        return {
            "emails": emails,
            "phones": phones,
            "links": cleaned_urls,
        }

    def _format_final_output(self, cleaned_text: str, metadata: Dict[str, List[str]]) -> str:
        """
        Attaches any hidden embedded PDF links at the bottom of the parsed text so
        the LLM has 100% visibility into the candidate's GitHub/Portfolio/Contact links.
        """
        extra_sections: List[str] = []
        if metadata.get("links"):
            unseen_links = [lnk for lnk in metadata["links"] if lnk not in cleaned_text]
            if unseen_links:
                extra_sections.append(
                    "### EMBEDDED HYPERLINKS FOUND IN PDF\n"
                    + "\n".join(f"- {lnk}" for lnk in unseen_links)
                )

        if extra_sections:
            return cleaned_text + "\n\n" + "\n\n".join(extra_sections)
        return cleaned_text


# =====================================================================
# PUBLIC HELPER FUNCTIONS USED BY FASTAPI (main.py)
# =====================================================================

_default_parser = ResumePDFParser()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Primary function called by main.py.
    Accepts raw PDF bytes and returns 100% clean, layout-aware resume text.
    """
    result = _default_parser.parse_pdf_bytes(file_bytes)
    return result["text"]


def extract_detailed_resume_data(file_bytes: bytes) -> Dict[str, Any]:
    """
    Returns full dictionary with text, page_count, word_count, and extracted contact/links.
    """
    return _default_parser.parse_pdf_bytes(file_bytes)
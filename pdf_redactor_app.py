"""
PDF Redaction Tool - Streamlit Version
Developed for CA RAJESH SHARMA, AMRAVATI
"""

import streamlit as st
import fitz  # PyMuPDF
import re
from PIL import Image
import io
import tempfile
import os

# Page configuration
st.set_page_config(
    page_title="PDF Redaction Tool",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%);
        padding: 20px;
        border-radius: 10px;
        text-align: center;
        color: white;
        margin-bottom: 30px;
    }
    .main-title {
        font-size: 2.5em;
        font-weight: bold;
        margin: 0;
    }
    .sub-title {
        font-size: 1.2em;
        margin-top: 10px;
    }
    .developer-info {
        font-size: 1em;
        margin-top: 5px;
        font-style: italic;
    }
    .stButton>button {
        width: 100%;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
    <div class="main-header">
        <div class="main-title">🔒 PDF Redaction Tool</div>
        <div class="sub-title">Advanced Pattern Detection & Manual Redaction</div>
        <div class="developer-info">Developed for CA RAJESH SHARMA - AMRAVATI</div>
    </div>
""", unsafe_allow_html=True)

class PDFRedactor:
    """Core redaction functionality"""
    
    PATTERNS = {
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'phone': r'\b(\+\d{1,2}\s?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b',
        'date': r'\b\d{1,2}[-./]\d{1,2}[-./]\d{2,4}\b',
        'pan': r'\b[A-Z]{5}\d{4}[A-Z]{1}\b',
        'aadhaar': r'\b\d{4}\s?\d{4}\s?\d{4}\b',
        'year': r'\b(19|20)\d{2}\b',
        'firm_ms': r'M/[Ss]\.?\s+[A-Za-z][A-Za-z\s&.,()]+(?:\s|$|\.|\n)'
    }
    
    PATTERN_NAMES = {
        'email': '📧 Email Addresses',
        'phone': '📞 Phone Numbers',
        'date': '📅 Dates (DD-MM-YYYY, DD.MM.YYYY, DD/MM/YYYY)',
        'pan': '🆔 PAN Numbers',
        'aadhaar': '🔢 Aadhaar Numbers',
        'year': '📆 Years (1900-2099)',
        'firm_ms': '🏢 Firm Names (M/S)'
    }
    
    def __init__(self, pdf_bytes):
        self.doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
    def find_matches(self, patterns, custom_keywords=None):
        """Find all pattern matches"""
        matches = []
        
        for page_num in range(len(self.doc)):
            page = self.doc[page_num]
            page_text = page.get_text()
            
            if patterns:
                for pattern_name in patterns:
                    if pattern_name in self.PATTERNS:
                        regex = re.compile(self.PATTERNS[pattern_name])
                        
                        for match in regex.finditer(page_text):
                            matched_text = match.group().strip()
                            text_instances = page.search_for(matched_text)
                            
                            for rect in text_instances:
                                matches.append({
                                    'page': page_num,
                                    'rect': rect,
                                    'text': matched_text[:50],
                                    'type': pattern_name
                                })
            
            if custom_keywords:
                for keyword in custom_keywords:
                    keyword = keyword.strip()
                    if keyword:
                        areas = page.search_for(keyword)
                        for area in areas:
                            matches.append({
                                'page': page_num,
                                'rect': area,
                                'text': keyword,
                                'type': 'custom'
                            })
        
        return matches
    
    def apply_redactions(self, matches, color=(0, 0, 0)):
        """Apply redactions and return redacted PDF bytes"""
        for match in matches:
            page = self.doc[match['page']]
            page.add_redact_annot(match['rect'], fill=color)
            page.apply_redactions()
        
        # Save to bytes
        pdf_bytes = self.doc.tobytes()
        return pdf_bytes
    
    def get_page_image(self, page_num, zoom=2.0, highlight_rects=None, color=(255, 255, 0)):
        """Render page as image with optional highlights"""
        page = self.doc[page_num]
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Draw highlights
        if highlight_rects:
            from PIL import ImageDraw
            draw = ImageDraw.Draw(img, 'RGBA')
            for rect in highlight_rects:
                if rect['page'] == page_num:
                    r = rect['rect']
                    scaled = [r.x0*zoom, r.y0*zoom, r.x1*zoom, r.y1*zoom]
                    draw.rectangle(scaled, fill=(*color, 100), outline=(255, 0, 0, 255), width=2)
        
        return img
    
    def get_page_text(self, page_num):
        """Get text from page"""
        return self.doc[page_num].get_text()
    
    def close(self):
        """Close document"""
        self.doc.close()

# Initialize session state
if 'pdf_data' not in st.session_state:
    st.session_state.pdf_data = None
if 'redactor' not in st.session_state:
    st.session_state.redactor = None
if 'matches' not in st.session_state:
    st.session_state.matches = []
if 'selected_indices' not in st.session_state:
    st.session_state.selected_indices = []
if 'current_page' not in st.session_state:
    st.session_state.current_page = 0

# Sidebar
with st.sidebar:
    st.header("📁 Upload PDF")
    uploaded_file = st.file_uploader("Choose a PDF file", type=['pdf'])
    
    if uploaded_file:
        st.session_state.pdf_data = uploaded_file.read()
        if st.session_state.redactor:
            st.session_state.redactor.close()
        st.session_state.redactor = PDFRedactor(st.session_state.pdf_data)
        st.success(f"✅ Loaded: {uploaded_file.name}")
        st.info(f"📄 Pages: {len(st.session_state.redactor.doc)}")
    
    st.divider()
    
    # Pattern Selection
    if st.session_state.redactor:
        st.header("🔍 Auto Detection")
        
        selected_patterns = []
        for key, name in PDFRedactor.PATTERN_NAMES.items():
            if st.checkbox(name, key=f"pattern_{key}"):
                selected_patterns.append(key)
        
        st.subheader("Custom Keywords")
        custom_keywords_input = st.text_area(
            "Enter keywords (comma-separated)",
            placeholder="Confidential, Private, Secret",
            height=80
        )
        
        if st.button("🔍 Detect Patterns", type="primary"):
            if selected_patterns or custom_keywords_input.strip():
                custom_keywords = [k.strip() for k in custom_keywords_input.split(',') if k.strip()]
                
                with st.spinner("Detecting patterns..."):
                    st.session_state.matches = st.session_state.redactor.find_matches(
                        selected_patterns, 
                        custom_keywords
                    )
                    st.session_state.selected_indices = list(range(len(st.session_state.matches)))
                
                st.success(f"✅ Found {len(st.session_state.matches)} items!")
            else:
                st.warning("Please select patterns or enter keywords")
        
        st.divider()
        
        # Redaction Color
        st.header("🎨 Redaction Color")
        color_hex = st.color_picker("Choose color", "#000000")
        # Convert hex to RGB (0-1 range)
        rgb = tuple(int(color_hex.lstrip('#')[i:i+2], 16)/255 for i in (0, 2, 4))
        
        st.divider()
        
        # Stats
        if st.session_state.matches:
            st.header("📊 Statistics")
            st.metric("Total Detected", len(st.session_state.matches))
            st.metric("Selected for Redaction", len(st.session_state.selected_indices))
            
            # By type
            st.subheader("By Type")
            type_counts = {}
            for match in st.session_state.matches:
                t = match['type']
                type_counts[t] = type_counts.get(t, 0) + 1
            
            for t, count in type_counts.items():
                st.write(f"• {t}: {count}")

# Main content
if st.session_state.redactor:
    # Page navigation
    col1, col2, col3, col4, col5 = st.columns([1, 2, 2, 2, 1])
    
    with col1:
        if st.button("⬅️ Previous"):
            if st.session_state.current_page > 0:
                st.session_state.current_page -= 1
    
    with col3:
        total_pages = len(st.session_state.redactor.doc)
        st.session_state.current_page = st.number_input(
            "Page",
            min_value=1,
            max_value=total_pages,
            value=st.session_state.current_page + 1,
            key="page_input"
        ) - 1
    
    with col5:
        if st.button("Next ➡️"):
            if st.session_state.current_page < len(st.session_state.redactor.doc) - 1:
                st.session_state.current_page += 1
    
    st.markdown(f"### 📄 Page {st.session_state.current_page + 1} of {len(st.session_state.redactor.doc)}")
    
    # Display PDF page with highlights
    selected_matches = [st.session_state.matches[i] for i in st.session_state.selected_indices]
    page_img = st.session_state.redactor.get_page_image(
        st.session_state.current_page,
        zoom=2.0,
        highlight_rects=selected_matches
    )
    st.image(page_img, use_container_width=True)
    
    # Copy text button
    col_copy, col_space = st.columns([1, 3])
    with col_copy:
        if st.button("📋 Copy Page Text"):
            text = st.session_state.redactor.get_page_text(st.session_state.current_page)
            st.code(text, language=None)
            st.success("Text displayed above - copy manually")
    
    st.divider()
    
    # Matches list
    if st.session_state.matches:
        st.header("📋 Detected Items")
        st.info("💡 Uncheck items you DON'T want to redact")
        
        # Select/Deselect all
        col_sel1, col_sel2, col_sel3 = st.columns(3)
        with col_sel1:
            if st.button("✅ Select All"):
                st.session_state.selected_indices = list(range(len(st.session_state.matches)))
                st.rerun()
        with col_sel2:
            if st.button("❌ Deselect All"):
                st.session_state.selected_indices = []
                st.rerun()
        with col_sel3:
            if st.button("🗑️ Clear Detection"):
                st.session_state.matches = []
                st.session_state.selected_indices = []
                st.rerun()
        
        st.divider()
        
        # Display matches with checkboxes
        for idx, match in enumerate(st.session_state.matches):
            col_check, col_info = st.columns([1, 4])
            
            with col_check:
                is_selected = idx in st.session_state.selected_indices
                if st.checkbox("", value=is_selected, key=f"match_{idx}"):
                    if idx not in st.session_state.selected_indices:
                        st.session_state.selected_indices.append(idx)
                else:
                    if idx in st.session_state.selected_indices:
                        st.session_state.selected_indices.remove(idx)
            
            with col_info:
                st.text(f"[Page {match['page']+1}] {match['type']:12s} | {match['text']}")
        
        st.divider()
        
        # Apply redaction
        st.header("✅ Apply Redaction")
        
        if len(st.session_state.selected_indices) > 0:
            st.warning(f"⚠️ This will permanently redact {len(st.session_state.selected_indices)} items!")
            
            if st.button("🔒 Apply & Download Redacted PDF", type="primary"):
                with st.spinner("Applying redactions..."):
                    selected_matches = [st.session_state.matches[i] for i in st.session_state.selected_indices]
                    
                    # Create new redactor instance for output
                    output_redactor = PDFRedactor(st.session_state.pdf_data)
                    redacted_pdf = output_redactor.apply_redactions(selected_matches, rgb)
                    output_redactor.close()
                    
                    st.success("✅ Redaction complete!")
                    
                    # Download button
                    st.download_button(
                        label="⬇️ Download Redacted PDF",
                        data=redacted_pdf,
                        file_name="REDACTED_document.pdf",
                        mime="application/pdf"
                    )
        else:
            st.info("Select items from the list above to redact")
    
else:
    # Welcome screen
    st.markdown("""
        <div style='text-align: center; padding: 50px;'>
            <h2>👋 Welcome to PDF Redaction Tool</h2>
            <p style='font-size: 1.2em;'>Upload a PDF file from the sidebar to get started</p>
            <br>
            <h3>✨ Features:</h3>
            <ul style='text-align: left; display: inline-block;'>
                <li>🔍 Auto-detect sensitive information (PAN, Aadhaar, Email, Phone, etc.)</li>
                <li>📋 Custom keyword redaction</li>
                <li>👁️ Preview before applying</li>
                <li>🎨 Choose any redaction color</li>
                <li>📄 Page-by-page navigation</li>
                <li>✅ Select/deselect individual items</li>
                <li>⬇️ Download redacted PDF</li>
            </ul>
            <br>
            <p style='color: #666; font-style: italic;'>Developed for CA RAJESH SHARMA - AMRAVATI</p>
        </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>🔒 PDF Redaction Tool v1.0 | Developed for <strong>CA RAJESH SHARMA, AMRAVATI</strong></p>
        <p style='font-size: 0.9em;'>All redactions are permanent and cannot be undone. Always keep a backup of original files.</p>
    </div>
""", unsafe_allow_html=True)

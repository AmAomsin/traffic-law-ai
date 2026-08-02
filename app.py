import streamlit as st
import streamlit.components.v1 as components
from PyPDF2 import PdfReader
from openai import OpenAI
from streamlit_mic_recorder import mic_recorder
import tempfile
import os
import fitz  # PyMuPDF
from PIL import Image
import io
import base64
from dotenv import load_dotenv

def get_pdf_page_image(pdf_path, page_num, search_keyword=""):
    """
    ฟังก์ชันดึงหน้า PDF มาเป็นรูปภาพ และไฮไลต์คำที่ค้นหา
    """
    try:
        doc = fitz.open(pdf_path)
        # ป้องกันกรณีผู้ใช้ใส่เลขหน้าเกิน
        if page_num < 0 or page_num >= len(doc):
            return None, len(doc)
            
        page = doc[page_num]
        
        # ถ้าระบุ Keyword ให้ทำการค้นหาและไฮไลต์
        if search_keyword:
            # ค้นหาตำแหน่งพิกัดของคำบนหน้ากระดาษ
            text_instances = page.search_for(search_keyword)
            for inst in text_instances:
                # วาดกล่องสีเหลือง (RGB: 1, 1, 0) โปร่งแสงทับคำ
                page.draw_rect(inst, color=(1, 1, 0), fill=(1, 1, 0), fill_opacity=0.4)
                
        # แปลงหน้ากระดาษเป็นรูปภาพ (เพิ่ม resolution ด้วย matrix)
        zoom = 2.0  # ปรับความคมชัด
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        
        # แปลงข้อมูล Pixmap เป็นรูปภาพ PIL เพื่อให้ Streamlit แสดงผลได้
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        
        return img, len(doc)
    except Exception as e:
        return None, 0

# ==========================================
# 1. ตั้งค่าหน้าเว็บ และ TOS
# ==========================================
st.set_page_config(page_title="ผู้ช่วยกฎหมายจราจรอัจฉริยะ", page_icon="🚦")
st.title("นายบุ๊ก ผู้ช่วยกฎหมายจราจรไทย (Thai Traffic Law AI)")

# 1. ฟังก์ชันแปลงรูปภาพเป็นรหัส Base64
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return None

# 2. แปลงไฟล์สแตนดี้น้องบุ๊ค (ตรวจสอบชื่อไฟล์ให้ตรงกัน)
standee1_base64 = get_base64_image("side_nongbook.png")   # รอยยิ้มปกติ
standee2_base64 = get_base64_image("side_nongbook2.png")  # รอยยิ้มตลก (ตอนโดนจิ้ม)

# 3. ฝัง CSS และ HTML
if standee1_base64 and standee2_base64:
    st.markdown(
        f"""
        <style>
        .nong-book-standee {{
            position: fixed;
            bottom: 80px; 
            right: 20px;  
            width: 250px; 
            z-index: 999; 
            pointer-events: auto; /* เปิดให้รับการคลิก */
            cursor: pointer; 
            transition: opacity 0.3s ease, transform 0.3s ease;
        }}

        /* ซ่อนเมื่อเปิด Library Sidebar */
        :root:has([data-testid="stSidebar"][aria-expanded="true"]) .nong-book-standee {{
            opacity: 0 !important;
            visibility: hidden !important;
            transform: translateX(50px);
        }}

        /* ซ่อนเมื่อหน้าจอแคบ */
        @media (max-width: 1000px) {{
            .nong-book-standee {{
                opacity: 0 !important;
                visibility: hidden !important;
            }}
        }}
        </style>
        
        <img id="nong-book-img" src="data:image/png;base64,{standee1_base64}" 
             class="nong-book-standee" title="จิ้มผมสิครับ!">
        """,
        unsafe_allow_html=True
    )

    # 4. วิชามาร: ใช้ HTML Component ลอบส่ง JavaScript ไปสั่งการ
    components.html(
        f"""
        <script>
        // กระโดดออกจาก iframe เพื่อไปหาหน้าต่างเว็บหลัก (parent document)
        const parentDoc = window.parent.document;
        
        // ค้นหารูปน้องบุ๊คจาก ID ที่เราตั้งไว้
        const nongBook = parentDoc.getElementById('nong-book-img');
        
        if (nongBook) {{
            // ดักจับการคลิก
            nongBook.addEventListener('click', function() {{
                // 1. เปลี่ยนเป็นหน้าตลก
                nongBook.src = 'data:image/png;base64,{standee2_base64}';
                
                // 2. นับเวลา 1.5 วินาที แล้วสลับกลับเป็นหน้าปกติ
                setTimeout(function() {{
                    nongBook.src = 'data:image/png;base64,{standee1_base64}';
                }}, 1500);
            }});
        }}
        </script>
        """,
        height=0, width=0  # ซ่อน Component นี้ไม่ให้กินพื้นที่บนหน้าเว็บ
    )

if "tos_accepted" not in st.session_state:
    st.session_state.tos_accepted = False

if not st.session_state.tos_accepted:
    st.warning("""
    ## ⚠️ ข้อตกลงการใช้งาน (Terms of Service)

ระบบแชทบอทนี้จัดทำขึ้นเพื่อเป็นเครื่องมือช่วยค้นคว้าและสืบค้นข้อมูลเบื้องต้นเกี่ยวกับพระราชบัญญัติจราจรทางบก โดยอาศัยเทคนิค Retrieval-Augmented Generation (RAG) ในการค้นหาข้อมูลจากเอกสารอ้างอิง และใช้ปัญญาประดิษฐ์ (AI) เพื่อสรุปและอธิบายข้อมูลให้เข้าใจได้ง่าย

แม้ว่าระบบจะอ้างอิงข้อมูลจากเอกสารกฎหมายที่กำหนดไว้ ได้แก่

* พระราชบัญญัติจราจรทางบก พ.ศ. 2522
* พระราชบัญญัติจราจรทางบก (ฉบับที่ 13) พ.ศ. 2565

แต่ผลลัพธ์ที่แสดงอาจมีความคลาดเคลื่อนจากการประมวลผลของ AI หรืออาจไม่ครอบคลุมข้อเท็จจริงเฉพาะของแต่ละกรณี

**ข้อจำกัดของระบบ**

* ระบบนี้มีวัตถุประสงค์เพื่อการศึกษา การค้นคว้า และการให้ข้อมูลเบื้องต้นเท่านั้น
* ข้อมูลที่ได้รับไม่ถือเป็นคำปรึกษาทางกฎหมาย ความเห็นทางกฎหมาย หรือคำวินิจฉัยที่มีผลผูกพันตามกฎหมาย
* ผู้ใช้งานควรตรวจสอบข้อมูลจากเอกสารกฎหมายต้นฉบับ และใช้วิจารณญาณในการนำข้อมูลไปใช้

หากท่านมีข้อพิพาท คดีความ หรือประเด็นทางกฎหมายที่อาจก่อให้เกิดผลกระทบต่อสิทธิหรือหน้าที่ของตนเอง โปรดปรึกษาทนายความ ผู้เชี่ยวชาญด้านกฎหมาย หรือหน่วยงานราชการที่เกี่ยวข้องก่อนตัดสินใจดำเนินการใด ๆ

การใช้งานระบบนี้ถือว่าผู้ใช้งานรับทราบและยอมรับข้อจำกัดของระบบตามที่ระบุไว้ข้างต้น
    """)
    
    if st.button("✅ ฉันเข้าใจและยอมรับเงื่อนไข"):
        st.session_state.tos_accepted = True
        st.rerun()
    st.stop()

st.write("พิมพ์หรือพูดถามคำถามเกี่ยวกับกฎหมายจราจรได้เลย")

# ==========================================
# 2. ตั้งค่าระบบอ่าน PDF และเชื่อมต่อ API
# ==========================================
@st.cache_data
def load_pdf_text(pdf_path):
    if not os.path.exists(pdf_path):
        return ""
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

# โหลดไฟล์ทั้ง 3 เล่ม
text_main = load_pdf_text("law_2522.pdf")
text_update = load_pdf_text("law_2565.pdf")
text_guide = load_pdf_text("laws_2522_guide.pdf")

# รวมเนื้อหาทั้งหมดเข้าด้วยกัน
# AI จะได้ทั้งตรรกะกฎหมาย และตารางค่าปรับไปใช้วิเคราะห์พร้อมกัน
pdf_text = text_main + "\n\n--- อัปเดตกฎหมาย ---\n\n" + text_update + "\n\n--- คู่มือค่าปรับและบทลงโทษ ---\n\n" + text_guide

# 1. โหลดไฟล์และดึงค่า API Key (ต้องทำข้างนอกวงเล็บ)
load_dotenv()
api_key = os.getenv("TYPHOON_API_KEY")

# 2. ค่อยเรียกใช้งาน OpenAI แล้วป้อนตัวแปรเข้าไป
client = OpenAI(
    api_key=api_key,
    base_url="https://api.opentyphoon.ai/v1"
)

# ==========================================
# 3. จัดการประวัติการแชท (UI)
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history
for message in st.session_state.messages:
    if message["role"] == "assistant":
        # Apply Nong Book's PNG to the AI's messages
        with st.chat_message("assistant", avatar="nong_book.png"):
            st.markdown(message["content"])
    else:
        # You can use a standard emoji or another PNG for the user
        with st.chat_message("user", avatar="👤"):
            st.markdown(message["content"])

# ==========================================
# 4. ส่วนรับข้อมูลผู้ใช้ (ไมโครโฟน & ช่องพิมพ์)
# ==========================================

# ==========================================
# ส่วน UI ของ Sidebar (Library)
# ==========================================
st.sidebar.title("📚 คลังกฎหมายจราจร")
st.sidebar.markdown("---")

# ฟังก์ชันสำหรับรีเซ็ตหน้ากระดาษ (Callback)
def reset_page():
    st.session_state.current_page = 0

# 1. ให้ผู้ใช้เลือกหนังสือที่จะอ่าน
pdf_files = {
    "พ.ร.บ. จราจรทางบก 2522": "law_2522.pdf",
    "กฎหมายจราจรฉบับอัปเดต 2565": "law_2565.pdf",
    "คู่มือค่าปรับและบทลงโทษ": "laws_2522_guide.pdf"
}

# เพิ่ม on_change=reset_page เข้าไปใน selectbox
selected_book_name = st.sidebar.selectbox(
    "เลือกเอกสารอ้างอิง", 
    list(pdf_files.keys()),
    on_change=reset_page  # <--- จุดที่เพิ่มเข้ามา
)
selected_pdf_path = pdf_files[selected_book_name]

# 2. ช่องค้นหา Keyword
search_term = st.sidebar.text_input("🔍 ค้นหาคำในเอกสาร (เช่น สัญญาณไฟ, ค่าปรับ)")

# 3. ระบบเปลี่ยนหน้ากระดาษ (Pagination)
if "current_page" not in st.session_state:
    st.session_state.current_page = 0

col1, col2, col3 = st.sidebar.columns([1, 1, 1])
if col1.button("⬅️ ก่อนหน้า"):
    st.session_state.current_page = max(0, st.session_state.current_page - 1)
if col3.button("ถัดไป ➡️"):
    st.session_state.current_page += 1

# 4. เรียกใช้ฟังก์ชันและแสดงรูปภาพ PDF
pdf_image, total_pages = get_pdf_page_image(
    selected_pdf_path, 
    st.session_state.current_page, 
    search_term
)

if pdf_image:
    # แสดงเลขหน้าปัจจุบัน
    col2.markdown(f"<div style='text-align: center; margin-top: 5px;'>หน้า {st.session_state.current_page + 1}/{total_pages}</div>", unsafe_allow_html=True)
    # แสดงรูปภาพ PDF
    st.sidebar.image(pdf_image, use_container_width=True)
else:
    st.sidebar.error("ไม่สามารถโหลดไฟล์ PDF ได้ กรุณาตรวจสอบชื่อไฟล์")

# ==========================================
# (ส่วนโค้ดแชทบอทเดิมของคุณให้อยู่ในหน้าหลักต่อไป)
# ==========================================

user_prompt = None

# --- 4.1 ระบบไมโครโฟน ---
if 'show_mic' not in st.session_state:
    st.session_state.show_mic = False 

def toggle_mic_panel():
    st.session_state.show_mic = not st.session_state.show_mic

st.write("---") 

if not st.session_state.show_mic:
    st.button("↑ เปิดไมโครโฟน", on_click=toggle_mic_panel, use_container_width=True)
else:
    st.button("↓ ปิดแผงไมโครโฟน", on_click=toggle_mic_panel, use_container_width=True)
    with st.container():
        audio_data = mic_recorder(
            start_prompt="🔴 แตะเพื่อเริ่มพูด",
            stop_prompt="⏹️ แตะเพื่อหยุด",
            key='legal_mic',
            format="wav"
        )
        if audio_data:
            with st.spinner("⏳ กำลังแปลงเสียงเป็นข้อความ..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                    tmp_file.write(audio_data['bytes'])
                    tmp_audio_path = tmp_file.name
                
                try:
                    with open(tmp_audio_path, "rb") as audio_file:
                        response = client.audio.transcriptions.create(
                            model="typhoon-asr-realtime",
                            file=audio_file
                        )
                    user_prompt = response.text 
                    st.session_state.show_mic = False 
                except Exception as e:
                    st.error(f"เกิดข้อผิดพลาดในการแปลงเสียง: {e}")
                finally:
                    if os.path.exists(tmp_audio_path):
                        os.remove(tmp_audio_path)

# --- 4.2 ระบบช่องพิมพ์ ---
typed_text = st.chat_input("เช่น: ขับรถชนท้ายคันอื่น ใครผิด?")
if typed_text:
    user_prompt = typed_text

# ==========================================
# 5. ประมวลผลคำตอบจาก AI (RAG + LLM)
# ==========================================
if user_prompt:
    # 👤 แสดงคำถามผู้ใช้ (สามารถใส่ Emoji หรือรูปโปรไฟล์ผู้ใช้ได้)
    st.chat_message("user", avatar="👤").write(user_prompt)
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    
    # 👨‍⚖️ แสดงการพิมพ์ตอบกลับของน้องบุ๊ค (แทนที่ด้วยโค้ด Step 3)
    with st.chat_message("assistant", avatar="nong_book.png"):
        with st.spinner("⏳ น้องบุ๊คกำลังค้นหาข้อกฎหมาย..."):
            
            # --- 5.1 ระบบ Query Expansion (หา Keyword) ---
            search_terms = []
            # แก้ไขบรรทัดนี้ ให้ครอบคลุมคำว่า "ชน" เฉยๆ ด้วย
            if "ชน" in user_prompt or "เบรก" in user_prompt or "ระยะ" in user_prompt:
                search_terms = ["ระยะที่จะหยุดรถได้โดยปลอดภัย", "หยุดกะทันหัน", "ประมาท"]
            elif "เมา" in user_prompt or "แอลกอฮอล์" in user_prompt:
                search_terms = ["เมาสุรา", "ปริมาณแอลกอฮอล์"]
            elif "ความเร็ว" in user_prompt or "ซิ่ง" in user_prompt:
                search_terms = ["อัตราความเร็ว", "ขับรถเร็ว"]
            
            # ดันคำถามต้นฉบับเข้าไปค้นหาเสมอ เพื่อความแม่นยำ
            search_terms.append(user_prompt)

            # --- 5.2 ดึงเนื้อหาจาก PDF (RAG) ---
            relevant_chunks = ""
            for term in search_terms:
                start_index = pdf_text.find(term)
                if start_index != -1:
                    start = max(0, start_index - 1500)
                    end = min(len(pdf_text), start_index + 1500)
                    relevant_chunks += pdf_text[start:end] + "\n\n...\n\n"

            if relevant_chunks == "":
                relevant_chunks = pdf_text[:4000]

            context_snippet = relevant_chunks

            # --- 5.3 ส่งให้ AI ประมวลผล (LLM) ---
            system_instruction = f"""คุณคือ "คู่หูเรื่องกฎหมาย" ที่คอยช่วยค้นหาและสรุปข้อมูลจาก พ.ร.บ. จราจรทางบก
            หน้าที่และเงื่อนไขในการตอบของคุณ (ต้องปฏิบัติตามอย่างเคร่งครัด):
            
            1. ขอบเขตข้อมูล: วิเคราะห์และตีความหลักการกฎหมายจากเนื้อหาที่ให้มาด้านล่างนี้เท่านั้น
            2. การวิเคราะห์อุบัติเหตุ: ให้วิเคราะห์ความผิดหรือความถูกต้องของ "ทุกฝ่ายที่เกี่ยวข้อง" อย่างเป็นกลาง และระวังการใช้สรรพนาม (ผู้ชน vs ผู้ถูกชน) ให้ถูกต้องตามตรรกะ
            3. การรับมือกับคำทักทาย: ตอบกลับอย่างเป็นกันเอง
            4. การรับมือกับข้อความมั่ว: หากข้อความไม่มีความหมาย ให้ตอบว่า "ขออภัยครับ คู่หูไม่แน่ใจว่าคุณหมายถึง..."
            5. กฎเหล็กเรื่องการอ้างอิง: "ห้าม" พิมพ์ตัวเลขมาตรา (เช่น มาตรา 40) ลงในคำตอบโดยเด็ดขาด ให้อธิบายเฉพาะหลักการ
            6. รูปแบบการจบท้าย: สรุปคำตอบให้สั้น กระชับ และจบท้ายด้วย 👉 *"มีรายละเอียดเหตุการณ์เพิ่มเติม หรือมีข้อกฎหมายอื่นที่อยากให้คู่หูช่วยค้นหาอีกไหมครับ?"*
            
            7. 🚨 กฎเหล็กด้านบริบทจราจรไทย (Thailand Traffic Context): 
               - ประเทศไทย "ขับรถชิดซ้าย" เลนขวาจึงมีไว้สำหรับแซง, ใช้ความเร็วสูง, หรือรอเลี้ยวขวาเท่านั้น
            
            8. 🚨 การระบุบทลงโทษ (Penalties): 
               - หากเนื้อหา "ไม่มี" ระบุบทลงโทษ ห้ามขู่ผู้ใช้ด้วยคำว่า ยึดรถ, เพิกถอนใบอนุญาต, หรือจำคุก โดยเด็ดขาด
               - หากเนื้อหามีระบุค่าปรับ (เช่น ปรับ 400 บาท หรือ 500 บาท) จากคู่มือค่าปรับ ให้คุณสรุปจำนวนเงินนั้นแจ้งแก่ผู้ใช้ด้วยเสมอ, ให้สรุปตามจริงห้ามขยายความ
            
            9. 🚨 กฎเหล็กด้านภาษา (THAI NATIVE SPEAKER ONLY): 
               - ตอบเป็นภาษาไทยที่ถูกต้องและเป็นธรรมชาติเท่านั้น ห้ามแปลความหมายจากภาษาจีน และ "ห้าม" มีตัวอักษรภาษาจีน (เช่น 优先, 视线, 秩序, 资格) หรือภาษาต่างประเทศหลุดมาเด็ดขาด

            10. 🚨 นิยามคำศัพท์และกฎเฉพาะ (Specific Knowledge):
               - "ใบ พ.ร.บ." หมายถึง "ประกันภัยรถยนต์ภาคบังคับ" (ไม่ใช่ใบขับขี่)
               - "ป้ายวงกลม/ป้ายภาษี" หมายถึง "เครื่องหมายแสดงการเสียภาษีประจำปี"
               - 🚦 กฎไฟเหลือง: ให้เตรียมหยุดรถ "เว้นแต่" เลยเส้นให้หยุดไปแล้วจึงจะขับผ่านได้
               - 🚦 กฎเลี้ยวซ้าย: ห้ามเลี้ยวซ้ายตอนไฟแดง "เว้นแต่" จะมีป้ายระบุว่า "เลี้ยวซ้ายผ่านตลอด"
               - 📱 การพกใบขับขี่: ใช้ใบขับขี่ตัวจริง หรือใบขับขี่ดิจิทัลผ่านแอป DLT Smart Licence ได้ (แต่ใช้ "สำเนาถ่ายเอกสาร" ไม่ได้)

            ประวัติการสนทนาก่อนหน้า:
            {st.session_state.messages[-3:] if len(st.session_state.messages) >= 3 else st.session_state.messages}

            เนื้อหากฎหมายที่ใช้อ้างอิง:
            {context_snippet}
            """

            try:
                response = client.chat.completions.create(
                    model="typhoon-v2.5-30b-a3b-instruct", # เปลี่ยนชื่อโมเดลเป็นรุ่นที่มีให้ใช้ปัจจุบันได้เลยครับ
                    messages=[
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.3,
                    max_tokens=768 
                )
                
                reply_text = response.choices[0].message.content
                
                # แสดงผลคำตอบ
                st.markdown(reply_text)
                st.session_state.messages.append({"role": "assistant", "content": reply_text})
                
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาดในการเชื่อมต่อ AI: {e}")

    # สั่งให้รีเฟรชหน้าจอ เพื่อปิดกล่องไมโครโฟน
    st.rerun()
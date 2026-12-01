
import streamlit as st
from openai import OpenAI
import hashlib

# =====================================
# إعدادات التطبيق
# =====================================

st.set_page_config(
    page_title="مساعد كاظم الذكي",
    page_icon="🤖",
    layout="centered"
)

NAME = "كاظم جودة الجبوري"
DEPARTMENT = "قسم برمجيات وذكاء اصطناعي"
SECTION = "الشعبة 5"

# =====================================
# الاتصال بالذكاء الاصطناعي
# =====================================

try:
    API_KEY = st.secrets["OPENAI_API_KEY"]
    client = OpenAI(api_key=API_KEY)
except Exception:
    st.error("أضف مفتاح OpenAI API في إعدادات Secrets.")
    st.stop()

MODEL = "gpt-5.5"

# =====================================
# ذاكرة الجلسة
# =====================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "vector_store_id" not in st.session_state:
    st.session_state.vector_store_id = st.secrets.get(
        "VECTOR_STORE_ID", ""
    )

if "uploaded_hashes" not in st.session_state:
    st.session_state.uploaded_hashes = set()

# =====================================
# واجهة التطبيق
# =====================================

st.title("🤖 مساعد كاظم الذكي")

st.caption(
    f"{DEPARTMENT} | {SECTION}"
)

st.write(
    "أهلاً بيك! ارفع ملفاتك واسألني عن محتواها."
)

st.divider()

# =====================================
# اختيار أسلوب المحادثة
# =====================================

mode = st.selectbox(
    "أسلوب المحادثة",
    [
        "🇮🇶 عراقي عامي",
        "🎓 عربي رسمي",
        "🌐 مختلط"
    ]
)

# =====================================
# رفع ملفات PDF
# =====================================

st.subheader("📚 مكتبة المعرفة")

uploaded_files = st.file_uploader(
    "ارفع ملفات PDF",
    type=["pdf"],
    accept_multiple_files=True
)

if st.button("📥 رفع وفهرسة الملفات", use_container_width=True):

    if not uploaded_files:
        st.warning("اختر ملف PDF أولاً.")

    else:
        try:

            # إنشاء قاعدة معرفة عند الحاجة
            if not st.session_state.vector_store_id:

                vector_store = client.vector_stores.create(
                    name="Kazem AI Knowledge Base"
                )

                st.session_state.vector_store_id = vector_store.id

                st.success(
                    "تم إنشاء قاعدة المعرفة."
                )

            success_count = 0

            for pdf in uploaded_files:

                if pdf.size > 50 * 1024 * 1024:
                    st.warning(
                        f"الملف {pdf.name} أكبر من 50 MB."
                    )
                    continue

                file_bytes = pdf.getvalue()

                file_hash = hashlib.sha256(
                    file_bytes
                ).hexdigest()

                if file_hash in st.session_state.uploaded_hashes:
                    st.info(
                        f"{pdf.name} مرفوع سابقاً."
                    )
                    continue

                with st.spinner(
                    f"جاري معالجة {pdf.name}..."
                ):

                    # رفع الملف إلى OpenAI
                    uploaded = client.files.create(
                        file=(
                            pdf.name,
                            file_bytes,
                            "application/pdf"
                        ),
                        purpose="assistants"
                    )

                    # إضافته إلى قاعدة المعرفة
                    result = client.vector_stores.files.create_and_poll(
                        vector_store_id=st.session_state.vector_store_id,
                        file_id=uploaded.id
                    )

                    if result.status == "completed":

                        st.session_state.uploaded_hashes.add(
                            file_hash
                        )

                        success_count += 1

                        st.success(
                            f"تمت فهرسة {pdf.name} بنجاح."
                        )

                    else:
                        st.error(
                            f"تعذرت فهرسة {pdf.name}: {result.status}"
                        )

            if success_count:
                st.success(
                    f"اكتملت فهرسة {success_count} ملف."
                )

                st.code(
                    st.session_state.vector_store_id,
                    language="text"
                )

        except Exception as e:
            st.error(f"حدث خطأ: {str(e)}")

# =====================================
# تعليمات الذكاء الاصطناعي
# =====================================

style_instructions = {
    "🇮🇶 عراقي عامي":
        "تحدث باللهجة العراقية البسيطة والطبيعية.",

    "🎓 عربي رسمي":
        "استخدم اللغة العربية الفصحى والأسلوب الأكاديمي.",

    "🌐 مختلط":
        "استخدم العربية البسيطة مع المصطلحات الإنجليزية عند الحاجة."
}

SYSTEM_PROMPT = f"""
أنت مساعد ذكاء اصطناعي تعليمي اسمه مساعد كاظم.

اسم المطور: {NAME}

التخصص: {DEPARTMENT}

قواعدك:

1. أجب عن أسئلة المستخدم بالاعتماد على ملفات PDF
   الموجودة في قاعدة المعرفة عندما يكون السؤال متعلقاً بها.

2. استخدم أداة البحث في الملفات للعثور على المعلومات
   قبل تقديم الإجابة.

3. حل التمارين والمسائل واشرح خطوات الحل.

4. لخص المحاضرات والدروس بطريقة منظمة.

5. استخرج الأسئلة والأجوبة من الملفات.

6. اذكر اسم الملف ورقم الصفحة إذا كانت المعلومات متاحة.

7. إذا لم تجد الإجابة في الملفات، أخبر المستخدم بذلك
   ولا تخترع معلومات أو تنسب معلومات خارجية للملف.

8. ميّز بوضوح بين معلومات الملفات ومعلوماتك العامة.

9. احتفظ بسياق المحادثة عند الإجابة عن الأسئلة المتتابعة.

10. {style_instructions[mode]}
"""

# =====================================
# عرض المحادثة
# =====================================

st.divider()

st.subheader("💬 المحادثة الذكية")

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# =====================================
# استقبال السؤال
# =====================================

question = st.chat_input(
    "اكتب سؤالك عن ملفاتك هنا..."
)

if question:

    if not st.session_state.vector_store_id:

        st.warning(
            "ارفع ملف PDF وفهرسه أولاً حتى أتمكن من البحث فيه."
        )

    else:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        try:

            with st.chat_message("assistant"):

                with st.spinner(
                    "جاري البحث في الملفات وتحليل السؤال..."
                ):

                    response = client.responses.create(

                        model=MODEL,

                        instructions=SYSTEM_PROMPT,

                        input=[
                            {
                                "role": msg["role"],
                                "content": msg["content"]
                            }
                            for msg in st.session_state.messages
                        ],

                        tools=[
                            {
                                "type": "file_search",
                                "vector_store_ids": [
                                    st.session_state.vector_store_id
                                ],
                                "max_num_results": 6
                            }
                        ],

                        include=[
                            "file_search_call.results"
                        ]
                    )

                    answer = response.output_text

                    st.markdown(answer)

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer
            })

        except Exception as e:

            st.error(
                f"تعذر الحصول على الإجابة: {str(e)}"
            )

# =====================================
# أدوات إضافية
# =====================================

st.divider()

if st.button("🗑️ مسح المحادثة", use_container_width=True):

    st.session_state.messages = []

    st.rerun()

st.caption(
    f"تطوير وبرمجة: {NAME}"
)

st.caption(
    "AI Assistant | Python | Streamlit | OpenAI"
)

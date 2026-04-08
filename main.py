import streamlit as st
from groq import Groq
import json
import os

# --- 1. SİSTEM AYARLARI ---
CURRENT_VERSION = "6.3"
st.set_page_config(page_title="Synx AI", page_icon="⚡", layout="wide")

DATA_FILE = "synx_memory.json"


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("version") != CURRENT_VERSION:
                    return {"version": CURRENT_VERSION, "user_name": "", "chats": {"Genel Sohbet": []},
                            "active_chat": "Genel Sohbet"}
                return data
        except:
            pass
    return {"version": CURRENT_VERSION, "user_name": "", "chats": {"Genel Sohbet": []}, "active_chat": "Genel Sohbet"}


if "db" not in st.session_state:
    st.session_state.db = load_data()

# --- CSS: AYDINLIK VE TEMİZ TEMA ---
st.markdown("""
    <style>
    .stApp { background-color: #ffffff; color: #1e1e1e; }
    [data-testid="stSidebar"] { background-color: #f8f9fa; border-right: 1px solid #eee; }
    .stChatInput textarea { border: 2px solid #3498db !important; border-radius: 12px !important; }
    .stChatMessage { background-color: #f1f3f4; border-radius: 15px; color: black; }
    /* Butonları daha şık gösteren küçük bir ayar */
    .stButton>button { border-radius: 8px; }
    </style>
    """, unsafe_allow_html=True)

# --- 2. API BAĞLANTISI ---
client = Groq(api_key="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")

# --- 3. GİRİŞ EKRANI ---
if not st.session_state.db["user_name"]:
    st.markdown("<h1 style='text-align: center;'>SYNX AI</h1>", unsafe_allow_html=True)
    isim = st.text_input("Kullanıcı Adı:", placeholder="İsminizi yazın...")
    if st.button("SİSTEMİ GİRİŞ YAP") and isim:
        st.session_state.db["user_name"] = isim
        save_data(st.session_state.db)
        st.rerun()
    st.stop()

# --- 4. YAN MENÜ (SOHBET YÖNETİMİ) ---
with st.sidebar:
    st.markdown(f"### Merhaba, {st.session_state.db['user_name']}")
    if st.button("➕ YENİ SOHBET", use_container_width=True):
        yeni_ad = f"Sohbet {len(st.session_state.db['chats']) + 1}"
        st.session_state.db["chats"][yeni_ad] = []
        st.session_state.db["active_chat"] = yeni_ad
        save_data(st.session_state.db)
        st.rerun()

    st.divider()
    st.markdown("#### 📂 Sohbetler")

    # Sohbetleri Listele ve Tek Tek Silme
    for chat_name in list(st.session_state.db["chats"].keys()):
        col1, col2 = st.columns([0.8, 0.2])

        if col1.button(chat_name, key=f"select_{chat_name}", use_container_width=True):
            st.session_state.db["active_chat"] = chat_name
            save_data(st.session_state.db)
            st.rerun()

        if col2.button("🗑️", key=f"del_{chat_name}"):
            del st.session_state.db["chats"][chat_name]
            if not st.session_state.db["chats"]:
                st.session_state.db["chats"] = {"Genel Sohbet": []}
            if st.session_state.db["active_chat"] == chat_name:
                st.session_state.db["active_chat"] = list(st.session_state.db["chats"].keys())[0]
            save_data(st.session_state.db)
            st.rerun()

    st.divider()
    # TÜM GEÇMİŞİ SİLME (Hata veren parametre kaldırıldı!)
    if st.button("⚠️ TÜM GEÇMİŞİ SIFIRLA", use_container_width=True):
        st.session_state.db["chats"] = {"Genel Sohbet": []}
        st.session_state.db["active_chat"] = "Genel Sohbet"
        save_data(st.session_state.db)
        st.rerun()

# --- 5. ANA PANEL ---
st.markdown("<h1 style='text-align: center;'>SYNX AI</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #666;'>Bilgiye kolayca ve hızlı bir şekilde ulaş</p>",
            unsafe_allow_html=True)

active_chat = st.session_state.db["active_chat"]
for msg in st.session_state.db["chats"][active_chat]:
    with st.chat_message(msg["role"]): st.markdown(msg["content"])

# --- 6. ZEKA MOTORU ---
if prompt := st.chat_input("Mesajınızı yazın..."):
    st.session_state.db["chats"][active_chat].append({"role": "user", "content": prompt})
    save_data(st.session_state.db)
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        system_instruction = (
            f"Adın Synx AI. Sadece Türkçe konuşan profesyonel bir asistansın. "
            f"Kullanıcı: {st.session_state.db['user_name']}. "
            f"Sadece Türkçe alfabesi kullan. Tasarımcını (Emir Avcı) sadece sorulursa söyle."
        )

        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_instruction},
                *[{"role": m["role"], "content": m["content"]} for m in st.session_state.db["chats"][active_chat]]
            ],
            temperature=0.3,
            stream=True
        )

        with st.chat_message("assistant"):
            res_place = st.empty()
            full_res = ""
            for chunk in completion:
                if chunk.choices[0].delta.content:
                    full_res += chunk.choices[0].delta.content
                    res_place.markdown(full_res + "▌")
            res_place.markdown(full_res)

        st.session_state.db["chats"][active_chat].append({"role": "assistant", "content": full_res})
        save_data(st.session_state.db)

    except Exception as e:
        st.error(f"Sistem Hatası: {e}")
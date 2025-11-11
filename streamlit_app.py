import streamlit as st
import joblib
import torch
import numpy as np
import os
from transformers import BertTokenizer, BertModel

# --- PENGATURAN HALAMAN ---
# Mengatur konfigurasi halaman. Ini harus menjadi perintah st pertama.
st.set_page_config(
    page_title="Analisis Sentimen Kematian Affan Kurniawan",
    page_icon="💬",
    layout="centered"
)

# --- FUNGSI CACHE UNTUK MEMUAT MODEL ---
# Ini adalah cara Streamlit untuk "mengingat" model
# sehingga tidak perlu di-load ulang setiap kali ada interaksi.

@st.cache_resource
def load_rf_model():
    """Memuat model Random Forest dari file."""
    MODEL_FILE = 'rf_bert_model_PosNeg.joblib'
    if not os.path.exists(MODEL_FILE):
        st.error(f"Error: File model '{MODEL_FILE}' tidak ditemukan.")
        return None
    try:
        model = joblib.load(MODEL_FILE)
        print("Model Random Forest berhasil dimuat.")
        return model
    except Exception as e:
        st.error(f"Error saat memuat model RF: {e}")
        return None

@st.cache_resource
def load_bert_model():
    """Memuat tokenizer dan model IndoBERT."""
    try:
        tokenizer = BertTokenizer.from_pretrained('indobenchmark/indobert-base-p1')
        bert_model = BertModel.from_pretrained('indobenchmark/indobert-base-p1')
        bert_model.eval()
        print("Model IndoBERT berhasil dimuat.")
        return tokenizer, bert_model
    except Exception as e:
        st.error(f"Error saat mengunduh/memuat IndoBERT: {e}")
        return None, None

# --- FUNGSI HELPER (SAMA SEPERTI DI FLASK) ---
def get_bert_embedding(text, tokenizer, bert_model):
    """Mengubah teks mentah menjadi vektor embedding BERT [CLS]."""
    if not tokenizer or not bert_model:
        return None
        
    inputs = tokenizer(text, return_tensors='pt', truncation=True, padding=True, max_length=512)
    with torch.no_grad():
        outputs = bert_model(**inputs)
    
    # Ambil embedding dari token [CLS]
    cls_embedding = outputs.last_hidden_state[:, 0, :].numpy()
    return cls_embedding

# --- MEMUAT MODEL ---
rf_model = load_rf_model()
tokenizer, bert_model = load_bert_model()

# --- ANTARMUKA APLIKASI (UI) ---
st.title("💬 Pendeteksian Sentimen")
st.caption("Analisis terhadap komentar terkait kematian Affan Kurniawan")

# Buat wadah (container) untuk input agar terlihat rapi
with st.container(border=True):
    comment_text = st.text_area(
        "Masukkan komentar untuk dianalisis:",
        placeholder="Tuliskan komentar di sini...",
        height=150
    )
    
    analyze_button = st.button("Analisis Sentimen", type="primary", use_container_width=True)

# --- LOGIKA KETIKA TOMBOL DITEKAN ---
if analyze_button:
    if rf_model is None or bert_model is None:
        st.error("Model tidak berhasil dimuat. Aplikasi tidak dapat berjalan.")
    elif not comment_text:
        st.warning("Mohon masukkan teks komentar terlebih dahulu.")
    else:
        # Tampilkan spinner "loading" saat model bekerja
        with st.spinner("Sedang menganalisis komentar..."):
            try:
                # 1. Dapatkan embedding dari BERT
                embedding = get_bert_embedding(comment_text, tokenizer, bert_model)
                
                if embedding is not None:
                    # 2. Prediksi menggunakan Random Forest
                    prediction = rf_model.predict(embedding)
                    probability = rf_model.predict_proba(embedding)
                    
                    # 3. Interpretasi hasil
                    sentiment_code = int(prediction[0])
                    sentiment = "Positif" if sentiment_code == 1 else "Negatif"
                    confidence = float(np.max(probability))
                    confidence_percent = f"{confidence * 100:.2f}%"

                    # 4. Tampilkan hasil
                    st.subheader("Hasil Analisis:")
                    if sentiment == "Positif":
                        st.success(f"**Sentimen: {sentiment}** (Dukungan, Simpati, Pujian)")
                    else:
                        st.error(f"**Sentimen: {sentiment}** (Kritikan, Buruk)")
                    
                    # st.metric adalah cara bagus untuk menampilkan angka
                    st.metric(label="Tingkat Keyakinan", value=confidence_percent)

                else:
                    st.error("Gagal membuat embedding BERT.")
            
            except Exception as e:
                st.error(f"Terjadi kesalahan saat prediksi: {e}")
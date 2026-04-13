import streamlit as st
import pandas as pd
from fpdf import FPDF
import os
from datetime import datetime, timedelta

# --- 1. CONFIGURAÇÃO E BANCO DE DATOS ---
st.set_page_config(page_title="HUIOS - Gestão Escolar", layout="wide")

def iniciar_sistema():
    if not os.path.exists('db_alunos.csv'):
        pd.DataFrame(columns=["RA", "Nome", "Curso", "Status"]).to_csv('db_alunos.csv', index=False, sep=';', encoding='utf-8-sig')
    
    colunas_crono = ["Data", "Curso", "Aula_01", "Aula_02"]
    if not os.path.exists('db_cronograma.csv'):
        pd.DataFrame(columns=colunas_crono).to_csv('db_cronograma.csv', index=False, sep=';', encoding='utf-8-sig')
    else:
        try:
            temp_df = pd.read_csv('db_cronograma.csv', sep=';')
            if len(temp_df.columns) != 4: raise ValueError
        except:
            pd.DataFrame(columns=colunas_crono).to_csv('db_cronograma.csv', index=False, sep=';', encoding='utf-8-sig')

iniciar_sistema()

# --- 2. NAVEGAÇÃO LATERAL ---
st.sidebar.title("Escola HUIOS")
menu = st.sidebar.radio("Navegação", ["👥 Alunos", "📝 Inscrição", "📅 Cronograma", "🖨️ Relatórios"])

# --- 3. ABA: ALUNOS ---
if menu == "👥 Alunos":
    st.header("Lista de Alunos Matriculados")
    df_alunos = pd.read_csv('db_alunos.csv', sep=';')
    st.dataframe(df_alunos, use_container_width=True)

# --- 4. ABA: INSCRIÇÃO ---
elif menu == "📝 Inscrição":
    st.header("Matricular Novo Aluno")
    with st.form("form_matricula", clear_on_submit=True):
        nome = st.text_input("Nome Completo")
        curso = st.selectbox("Curso", ["Fundamentos do Evangelho", "Crescimento Espiritual"])
        if st.form_submit_button("Confirmar Matrícula"):
            if nome:
                df_atual = pd.read_csv('db_alunos.csv', sep=';')
                novo_ra = f"{datetime.now().year}{(len(df_atual) + 1):03d}"
                nova_linha = pd.DataFrame([[novo_ra, nome, curso, "Ativo"]], columns=["RA", "Nome", "Curso", "Status"])
                nova_linha.to_csv('db_alunos.csv', mode='a', header=False, index=False, sep=';', encoding='utf-8-sig')
                st.success(f"Aluno {nome} cadastrado com sucesso!")
            else:
                st.error("Preencha o nome.")

# --- 5. ABA: CRONOGRAMA ---
elif menu == "📅 Cronograma":
    st.header("Cronograma de Aulas")
    curso_sel = st.selectbox("Selecione a Disciplina:", ["Fundamentos do Evangelho", "Crescimento Espiritual"])
    
    with st.expander("➕ Adicionar Temas das Aulas"):
        hoje = datetime.now()
        prox_terca = hoje + timedelta(days=(1 - hoje.weekday() + 7) % 7)
        c1, c2, c3 = st.columns([1, 2, 2])
        d_aula = c1.date_input("Data", value=prox_terca)
        t1 = c2.text_input("1ª Aula (20:00)")
        t2 = c3.text_input("2ª Aula (21:10)")
        if st.button("Salvar no Calendário"):
            nova_aula = pd.DataFrame([[d_aula.strftime('%d/%m/%Y'), curso_sel, t1, t2]], columns=["Data", "Curso", "Aula_01", "Aula_02"])
            nova_aula.to_csv('db_cronograma.csv', mode='a', header=False, index=False, sep=';', encoding='utf-8-sig')
            st.success("Aulas registradas!")

    df_c = pd.read_csv('db_cronograma.csv', sep=';')
    st.table(df_c[df_c['Curso'] == curso_sel])

# --- 6. ABA: RELATÓRIOS (CORRIGIDA) ---
elif menu == "🖨️ Relatórios":
    st.header("Gerar Lista de Chamada")
    
    df_alunos = pd.read_csv('db_alunos.csv', sep=';')
    df_cron = pd.read_csv('db_cronograma.csv', sep=';')
    
    c_alvo = st.selectbox("Curso:", ["Fundamentos do Evangelho", "Crescimento Espiritual"])
    d_lista = st.date_input("Data:", value=datetime.now())
    d_str = d_lista.strftime('%d/%m/%Y')

    # Busca matérias
    aula_info = df_cron[(df_cron['Data'] == d_str) & (df_cron['Curso'] == c_alvo)]
    mat_texto = "Aulas não cadastradas" if aula_info.empty else f"1ª: {aula_info.iloc[0]['Aula_01']} | 2ª: {aula_info.iloc[0]['Aula_02']}"
    st.write(f"📝 **{mat_texto}**")

    # Botão de Gerar PDF com tratamento de erro
    if st.button("Preparar PDF"):
        lista_final = df_alunos[df_alunos['Curso'] == c_alvo]
        if not lista_final.empty:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", 'B', 16)
            pdf.cell(190, 10, f"Escola HUIOS - {c_alvo}", ln=True, align='C')
            pdf.set_font("Arial", size=10)
            pdf.cell(130, 10, mat_texto, 0)
            pdf.cell(60, 10, f"Data: {d_str}", 0, 1, 'R')
            pdf.ln(5)
            
            pdf.set_fill_color(220, 220, 220)
            pdf.cell(25, 10, "RA", 1, 0, 'C', True)
            pdf.cell(95, 10, "Nome", 1, 0, 'C', True)
            pdf.cell(70, 10, "Assinatura", 1, 1, 'C', True)
            
            for _, row in lista_final.iterrows():
                pdf.cell(25, 10, str(row['RA']), 1)
                pdf.cell(95, 10, str(row['Nome'])[:40], 1)
                pdf.cell(70, 10, "", 1)
                pdf.ln()
                
            pdf.output("lista.pdf")
            with open("lista.pdf", "rb") as f:
                st.download_button("📩 Clique para Baixar o PDF", f, file_name=f"Chamada_{c_alvo}_{d_str}.pdf")
        else:
            st.warning("Nenhum aluno neste curso.")
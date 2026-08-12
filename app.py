import streamlit as st
import sqlite3 as sql
import pandas as pd
import os
import shutil
import time
import json
from PIL import Image, ImageOps


def padronizar_imagem(caminho_imagem, tamanho=(100, 120)):
    img = Image.open(caminho_imagem)
    img_padrao = ImageOps.fit(img, tamanho, Image.Resampling.LANCZOS)
    return img_padrao

@st.cache_resource
def inicializar_bancos():
    con = sql.connect("alunos.db", check_same_thread=False)
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS alunos(
                id INTEGER PRIMARY KEY,
                nome TEXT,
                idade INTEGER,
                turma TEXT,
                notas REAL,
                nota_media REAL,
                parente_resp TEXT,
                foto_path TEXT)""")
    con.commit()

    cont = sql.connect("turmas.db", check_same_thread=False)
    curt = cont.cursor()
    curt.execute("""CREATE TABLE IF NOT EXISTS turmas(
                id INTEGER PRIMARY KEY,
                turma TEXT,
                provas INT,
                alunos TEXT,
                capacidade INT)""")
    cont.commit()

    return con, cur, cont, curt

con, cur, cont, curt = inicializar_bancos()

def salvar_foto_e_caminho(arquivo_upload, nome_arquivo_destino, id_aluno):
    pasta = "fotos_alunos"
    if not os.path.exists(pasta):
        os.makedirs(pasta)

    caminho_completo = os.path.join(pasta, nome_arquivo_destino)

    with open(caminho_completo, "wb") as buffer:
        shutil.copyfileobj(arquivo_upload, buffer)

    cur.execute("UPDATE alunos SET foto_path = ? WHERE id = ?", (caminho_completo, id_aluno))
    con.commit()



with st.sidebar:
    escolha = st.selectbox("OPÇÕES",["Menu","Cadastro de Turma","Cadastro dos Alunos","Informações dos Alunos","Adicionar nota","Transferência de Alunos","Remoção de Alunos"])

if escolha == "Menu":
    st.title("Bem vindo ao School.Ai")
    curt.execute("SELECT turma FROM turmas WHERE provas IS NOT NULL ")
    todas_turmas = curt.fetchall()
    quantidade_turmas = len(todas_turmas)
    if quantidade_turmas <= 0:
        st.subheader("Quantidade de Turmas ainda não disponíveis")
        st.write("(Configura a turma na aba 'Cadastro de Turma')")      
    else: 
        colunas = st.columns([1, 2])
        lista_limpa = [t[0] for t in todas_turmas]
        col1, col2 = st.columns(2)
        with col1:
            st.subheader(f"Quantidade de turmas")
            st.subheader(quantidade_turmas)

        with col2:
            st.subheader("Turmas:")
            texto_turmas = ", ".join(lista_limpa)
            st.subheader(texto_turmas)
    st.markdown("---")
    st.header("Melhores alunos")
    cur.execute("SELECT nome, nota_media, turma FROM alunos WHERE nota_media IS NOT NULL")
    notas_total = cur.fetchall()
    if notas_total == []:
        st.subheader("Nenhuma aluno possui nota ainda, cadastre as notas, para ver o ranking")
    else:
        notas_ordenadas = sorted(notas_total, key=lambda x: x[1] if x[1] is not None else 0.0, reverse=True)
        dados_ranking = []
        for i, aluno in enumerate(notas_ordenadas, start=1):
            nota_formatada = aluno[1] if aluno[1] is not None else 0
                
            dados_ranking.append({
                "Posição":i ,
                "Nome": aluno[0],
                "Nota": nota_formatada,
                "Turma": aluno[2]
            })
        df = pd.DataFrame(dados_ranking)
        st.dataframe(df, hide_index=True, width='stretch')

elif escolha == "Cadastro de Turma":
    curt.execute("SELECT DISTINCT turma FROM turmas")
    op = ["Nova Turma", "Configurar turma"]
    op_escolhida = st.selectbox("Turmas", options= op)
    if op_escolhida == "Nova Turma":
        nova_turma = st.text_input("Qual o nome da nova turma? ")
        if st.button("Confirmar nova turma?"):
            if nova_turma.strip():
                curt.execute("INSERT INTO turmas (turma) VALUES (?)", (nova_turma,))
                cont.commit()
                st.success(f"Turma {nova_turma} adicionada")
                time.sleep(2)
                st.rerun()
            else:
                st.warning("Por favor, digite o nome da turma antes de cadastrar.")
    else:
        curt.execute("SELECT turma FROM turmas")
        turmas = curt.fetchall()
        turmas_limpa = [turma[0] for turma in turmas]
        if len(turmas_limpa) == 0:
            st.text("Cadastre uma nova turma primeiro")
        else:
            turma_escolhida = st.selectbox("Turmas", options= turmas_limpa)
            q_provas = st.number_input(f"Quantas provas a turma {turma_escolhida} terá? ", step=1, value=0, min_value=0)
            if q_provas != 0:
                curt.execute("UPDATE turmas SET provas = ? WHERE turma = ?", (q_provas, turma_escolhida))
                cont.commit()
            resposta = st.text_input(f"Existe uma capacidade máxima de alunos para a turma {turma_escolhida}? (s/n)")
            if resposta == "s":
                capacidade = st.number_input(f"Qual a capacidade máxima de alunos da turma {turma_escolhida}? ", step=1, value=0, min_value=0)
            elif resposta == "n":
                capacidade = -1
            else:
                st.warning("Responda com 's' ou 'n'")

            if st.button("Confirmar informações da turma") and capacidade and q_provas:
                curt.execute("UPDATE turmas SET capacidade = ?, provas = ? WHERE turma = ?", (capacidade, q_provas, turma_escolhida))
                cont.commit()
                st.success("Turma atualizada com sucesso, já disponível para cadastro de alunos")
                time.sleep(2)
                st.rerun()
        
elif escolha == "Cadastro dos Alunos":
    st.header("Cadastro")
    st.markdown("---")
    nome_aluno = st.text_input("Nome completo do aluno")
    idade_aluno = st.number_input("Idade do aluno", step=1, value=1)
    curt.execute("SELECT turma FROM turmas WHERE provas IS NOT NULL")
    turmas_possiveis = curt.fetchall()
    if len(turmas_possiveis) == 0:
        st.text("Cadastre a turma completamente na aba 'Cadastro de Turma' e ela ficará disponível")
    else:
        turmas_possiveis_limpas = [t[0] for t in turmas_possiveis]
        turma_escolhida = st.selectbox("Qual é a turma do aluno?", options=turmas_possiveis_limpas)
        st.write("OBS:. Se a turma não aparece como opção, atualize-a no 'Cadastro de turma' antes")
        parente_resp = st.text_input("Nome do responsável do aluno")
        foto_upload = st.file_uploader("Escolha a foto do aluno", type=["jpg", "png"])
        st.markdown("---")

        if st.button("Cadastrar Aluno"):
            cur.execute("SELECT id FROM alunos WHERE nome = ?", (nome_aluno,))
            aluno_cadastrado = cur.fetchone()
            
            if aluno_cadastrado is not None:
                st.warning("Aluno já foi cadastrado anteriormente")
            else:
                if nome_aluno and idade_aluno and turma_escolhida and parente_resp:
                    curt.execute("SELECT capacidade, alunos FROM turmas WHERE turma = ?", (turma_escolhida,))
                    capacidade, alunos_json = curt.fetchone()

                    if alunos_json:
                        lista_alunos = json.loads(alunos_json)
                    else:
                        lista_alunos = []

                    if capacidade != -1 and len(lista_alunos) >= capacidade:
                        st.warning("Capacidade máxima da turma atingida")
                    else:
                        lista_alunos.append(nome_aluno)

                        cur.execute("INSERT INTO alunos (nome, idade, turma, parente_resp) VALUES (?, ?, ?, ?)", 
                                    (nome_aluno, idade_aluno, turma_escolhida, parente_resp))
                        con.commit()
                        id_novo = cur.lastrowid

                        curt.execute("UPDATE turmas SET alunos = ? WHERE turma = ?", 
                                     (json.dumps(lista_alunos), turma_escolhida))
                        cont.commit()

                        if foto_upload is not None:
                            nome_arquivo = f"aluno_{id_novo}.jpg"
                            salvar_foto_e_caminho(foto_upload, nome_arquivo, id_novo)
                            
                        st.success("Aluno cadastrado!")
                else:
                    st.error("Preencha todos os campos (foto opcional)")

elif escolha == "Informações dos Alunos":
    st.header("Informações dos Alunos")
    curt.execute("SELECT turma FROM turmas WHERE provas IS NOT NULL")
    turma_cadastrada = curt.fetchall()
    turma_cadastrada_limpa = [turma[0] for turma in turma_cadastrada]

    if not turma_cadastrada_limpa:
        st.info("Nenhuma turma configurada ainda.")
    else:
        st.write("Filtro por turmas:")
        turma_e = st.selectbox("Turmas:", options=turma_cadastrada_limpa)

        cur.execute(
            "SELECT id, nome, foto_path, turma, nota_media, parente_resp FROM"
            " alunos WHERE turma = ? ",
            (turma_e,),
        )
        todos_alunos = cur.fetchall()

        if not todos_alunos:
            st.warning("Nenhum aluno cadastrado nesta turma.")
        else:
            NUM_COLUNAS = 2
            cols = st.columns(NUM_COLUNAS)

            for idx, aluno in enumerate(todos_alunos):
                col_atual = cols[idx % NUM_COLUNAS]

                with col_atual:
                    with st.container(border=True):
                        c_foto, c_info = st.columns([1, 3])

                        with c_foto:
                            if aluno[2] and os.path.exists(aluno[2]):
                                # 💡 Padroniza a foto em 100px de largura por 120px de altura
                                foto_formatada = padronizar_imagem(
                                    aluno[2], tamanho=(100, 120)
                                )
                                st.image(foto_formatada)
                            else:
                                st.caption("Sem foto")

                        with c_info:
                            nota = 0 if aluno[4] is None else aluno[4]
                            st.markdown(f"**{aluno[1]}**")
                            st.caption(f"Turma: {aluno[3]} | Nota Média: {nota:.1f}")
                            st.caption(f"Resp.: {aluno[5]}")

elif escolha == "Adicionar nota":
    st.header("Lançamento de Notas")
    curt.execute("SELECT turma FROM turmas WHERE provas IS NOT NULL")
    turmas_cadastradas = [t[0] for t in curt.fetchall()]

    if not turmas_cadastradas:
        st.info("Nenhuma turma configurada ainda.")
    else:
        turma_selecionada = st.selectbox(
            "Selecione a Turma:", options=turmas_cadastradas
        )
        curt.execute(
            "SELECT provas, alunos FROM turmas WHERE turma = ?",
            (turma_selecionada,),
        )
        qtd_provas, alunos_json = curt.fetchone()

        alunos_turma = json.loads(alunos_json) if alunos_json else []

        if not alunos_turma or qtd_provas is None or qtd_provas == 0:
            st.warning("Esta turma não possui alunos ou não tem provas configuradas.")
        else:
            st.markdown("---")
            for nome_aluno in alunos_turma:
                cur.execute(
                    "SELECT id, foto_path, parente_resp, notas FROM alunos"
                    " WHERE nome = ? AND turma = ?",
                    (nome_aluno, turma_selecionada),
                )
                aluno_dados = cur.fetchone()

                if aluno_dados:
                    id_aluno, foto_path, resp, notas_json = aluno_dados
                    notas_existentes = (
                        json.loads(notas_json)
                        if notas_json
                        else [0.0] * qtd_provas
                    )
                    while len(notas_existentes) < qtd_provas:
                        notas_existentes.append(0.0)
                    with st.form(key=f"form_notas_{id_aluno}"):
                        col_card, col_inputs = st.columns([1.2, 2.8])
                        with col_card:
                            c_foto, c_info = st.columns([1, 2])
                            with c_foto:
                                if foto_path and os.path.exists(foto_path):
                                    foto_formatada = padronizar_imagem(
                                        foto_path, tamanho=(80, 90)
                                    )
                                    st.image(foto_formatada)
                                else:
                                    st.caption("Sem foto")

                            with c_info:
                                st.markdown(f"**{nome_aluno}**")
                                st.caption(f"Turma: {turma_selecionada}")
                                st.caption(f"Resp.: {resp}")
                        with col_inputs:
                            st.subheader("Notas das Provas")
                            cols_provas = st.columns(qtd_provas)
                            novas_notas = []

                            for i in range(qtd_provas):
                                with cols_provas[i]:
                                    nota_val = float(notas_existentes[i])
                                    n = st.number_input(
                                        f"Prova {i+1}",
                                        min_value=0.0,
                                        max_value=10.0,
                                        value=nota_val,
                                        step=0.5,
                                        key=f"nota_{id_aluno}_p{i}",
                                    )
                                    novas_notas.append(n)
                        submeter = st.form_submit_button(
                            f"Salvar Notas de {nome_aluno}", width='stretch'
                        )

                        if submeter:
                            media = (
                                sum(novas_notas) / len(novas_notas)
                                if novas_notas
                                else 0.0
                            )
                            notas_salvar = json.dumps(novas_notas)
                            cur.execute(
                                "UPDATE alunos SET notas = ?, nota_media = ?"
                                " WHERE id = ?",
                                (notas_salvar, round(media, 2), id_aluno),
                            )
                            con.commit()

                            st.success(
                                f"Notas de **{nome_aluno}** salvas!"
                                f" (Média: {media:.2f})"
                            )
                            time.sleep(1)
                            st.rerun()

elif escolha == "Transferência de Alunos":
    st.header("Transferência de Alunos")
    cur.execute("SELECT nome, turma FROM alunos ORDER BY nome ASC")
    lista_alunos = cur.fetchall()

    if not lista_alunos:
        st.info("Nenhum aluno cadastrado para realizar transferências.")
    else:
        dados_tabela = [{"Nome": a[0], "Turma": a[1]} for a in lista_alunos]
        st.dataframe(
            pd.DataFrame(dados_tabela),
            hide_index=True,
            width='stretch',
        )
        nomes_alunos = [a[0] for a in lista_alunos]
        aluno = st.selectbox("Escolha o aluno que deseja transferir:", options=nomes_alunos)
        turma_atual = next(a[1] for a in lista_alunos if a[0] == aluno)
        curt.execute(
            "SELECT turma FROM turmas WHERE provas IS NOT NULL AND turma != ?",
            (turma_atual,),
        )
        turmas_destino = [t[0] for t in curt.fetchall()]

        if not turmas_destino:
            st.warning(
                f"Não há outras turmas disponíveis para onde transferir {aluno}."
            )
        else:
            turma_destino = st.selectbox(
                f"Para qual turma deseja transferir o aluno {aluno}?",
                options=turmas_destino,
            )
            curt.execute(
                "SELECT alunos, capacidade FROM turmas WHERE turma = ?",
                (turma_destino,),
            )
            alunos_json_dest, cap_dest = curt.fetchone()
            curt.execute(
                "SELECT alunos FROM turmas WHERE turma = ?", (turma_atual,)
            )
            res_origem = curt.fetchone()
            alunos_json_origem = res_origem[0] if res_origem else None
            lista_dest = (
                json.loads(alunos_json_dest) if alunos_json_dest else []
            )
            lista_origem = (
                json.loads(alunos_json_origem) if alunos_json_origem else []
            )
            if cap_dest != -1 and len(lista_dest) >= cap_dest:
                st.error(
                    f"A turma **{turma_destino}** está lotada! (Capacidade"
                    f" máxima: {cap_dest})"
                )
            else:
                if st.button("Confirmar Transferência"):
                    if aluno in lista_origem:
                        lista_origem.remove(aluno)
                    lista_dest.append(aluno)
                    curt.execute(
                        "UPDATE turmas SET alunos = ? WHERE turma = ?",
                        (json.dumps(lista_origem), turma_atual),
                    )
                    curt.execute(
                        "UPDATE turmas SET alunos = ? WHERE turma = ?",
                        (json.dumps(lista_dest), turma_destino),
                    )
                    cont.commit()
                    cur.execute(
                        "UPDATE alunos SET turma = ? WHERE nome = ?",
                        (turma_destino, aluno),
                    )
                    con.commit()

                    st.success(
                        f"Aluno **{aluno}** transferido com sucesso para a"
                        f" turma **{turma_destino}**!"
                    )
                    time.sleep(2)
                    st.rerun()

elif escolha == "Remoção de Alunos":
    st.header("Escolha o aluno que deseja remover")
    cur.execute("SELECT nome FROM alunos")
    nome_alunos = cur.fetchall()
    if len(nome_alunos) == 0:
        st.text("Não há alunos cadastrados ainda, se dirija a página 'Cadastro dos Alunos'")
    else:
        nome_alunos_limpo = [aluno[0] for aluno in nome_alunos]
        aluno = st.selectbox("Alunos", options= nome_alunos_limpo)
        cur.execute("SELECT id, foto_path, parente_resp, notas, turma FROM alunos WHERE nome = ?", (aluno,))
        aluno_dados = cur.fetchone()
        id_aluno, foto_path, resp, notas_json, turma = aluno_dados
        if foto_path and os.path.exists(foto_path):
            c_foto, c_info = st.columns([1, 7])
            with c_foto:
                if foto_path and os.path.exists(foto_path):
                    foto_formatada = padronizar_imagem(
                        foto_path, tamanho=(80, 100)
                    )
                    st.image(foto_formatada)
                else:
                    st.caption("Sem foto")

            with c_info:
                st.markdown(f"**{aluno}**")
                st.caption(f"Turma: {turma}")
                st.caption(f"Resp.: {resp}")
            remover = st.button(f"Remover {aluno}", width='stretch')
            if remover:
                cur.execute("DELETE FROM alunos WHERE nome = ?", (aluno,))
                con.commit()
                st.success("Aluno removido com sucesso")
                time.sleep(2)
                st.rerun()


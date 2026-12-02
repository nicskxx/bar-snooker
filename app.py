import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg2

app = Flask(__name__)
app.secret_key = "PedroNicolas@2010"

# String de conexão do Neon
DATABASE_URL = "postgresql://neondb_owner:npg_aQBjFd7ngz2l@ep-bold-salad-bdezn28o-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

def conectar():
    return psycopg2.connect(DATABASE_URL)

# 1. Rota Principal: Pódio do Mês + Reset Automático na Virada do Mês
@app.route("/")
def index():
    conexao = conectar()
    cursor = conexao.cursor()

    # Verifica se precisamos zerar os pontos na virada do mês
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS controle_mes (
            id INT PRIMARY KEY,
            mes_atual INT
        );
    """)
    
    mes_atual_sistema = datetime.now().month

    cursor.execute("SELECT mes_atual FROM controle_mes WHERE id = 1;")
    registro_mes = cursor.fetchone()

    if not registro_mes:
        cursor.execute("INSERT INTO controle_mes (id, mes_atual) VALUES (1, %s);", (mes_atual_sistema,))
        conexao.commit()
    elif registro_mes[0] != mes_atual_sistema:
        # Virou o mês: zera os pontos de todos e atualiza o controle
        cursor.execute("UPDATE clientes SET pontos_mes = 0;")
        cursor.execute("UPDATE controle_mes SET mes_atual = %s WHERE id = 1;", (mes_atual_sistema,))
        conexao.commit()

    # Busca apenas clientes com mais de 0 pontos, ordenados para o pódio
    cursor.execute("""
        SELECT id, nome, instagram, pontos_mes 
        FROM clientes 
        WHERE pontos_mes > 0
        ORDER BY pontos_mes DESC, nome ASC 
        LIMIT 10;
    """)
    ranking = cursor.fetchall()

    cursor.close()
    conexao.close()
    
    return render_template("index.html", ranking=ranking)

# 2. Rota Sobre Nós / Como Funciona
@app.route("/sobre")
def sobre():
    return render_template("sobre.html")

# 3. Painel Administrativo: Login do Admin
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        usuario = request.form["usuario"]
        senha = request.form["senha"]

        if usuario == "Nicolas2027" and senha == "Srsnooker@2027":
            session["admin_logado"] = True
            flash("Login realizado com sucesso!", "sucesso")
            return redirect(url_for("admin_painel"))
        else:
            flash("Usuário ou senha incorretos.", "erro")

    return render_template("admin_login.html")

# Rota para remover check-ins/pontos individualmente
@app.route("/admin/remover/<int:cliente_id>", methods=["POST"])
def admin_remover_ponto(cliente_id):
    if not session.get("admin_logado"):
        return redirect(url_for("admin_login"))

    try:
        quantidade = int(request.form.get("quantidade", 1))
    except ValueError:
        quantidade = 1

    conexao = conectar()
    cursor = conexao.cursor()

    # Subtrai os pontos usando GREATEST para não descer abaixo de 0 na conta temporária
    cursor.execute("""
        UPDATE clientes 
        SET pontos_mes = GREATEST(0, pontos_mes - %s) 
        WHERE id = %s 
        RETURNING pontos_mes;
    """, (quantidade, cliente_id))
    
    resultado = cursor.fetchone()
    
    # Se após a remoção os pontos chegarem a 0, apaga o cliente do banco de dados
    if resultado and resultado[0] <= 0:
        cursor.execute("DELETE FROM clientes WHERE id = %s;", (cliente_id,))
        flash("Cliente removido por zerar os pontos!", "sucesso")
    else:
        flash("Check-in removido com sucesso!", "sucesso")

    conexao.commit()
    cursor.close()
    conexao.close()

    return redirect(url_for("admin_painel"))


# 4. Painel Administrativo Único: Gerenciar Check-ins, Cadastros, Edição e Listagem
@app.route("/admin/painel", methods=["GET", "POST"])
def admin_painel():
    if not session.get("admin_logado"):
        return redirect(url_for("admin_login"))

    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":
        # Ação 1: Atualização manual de pontos direto pelo painel
        cliente_id_atualizar = request.form.get("cliente_id_atualizar")
        if cliente_id_atualizar:
            try:
                novos_pontos = int(request.form.get("pontos", 0))
            except ValueError:
                novos_pontos = 0

            if novos_pontos <= 0:
                # Se zerou ou ficou negativo, apaga o registro do banco Neon
                cursor.execute("DELETE FROM clientes WHERE id = %s;", (cliente_id_atualizar,))
                flash("Cliente apagado do sistema por zerar os pontos.", "sucesso")
            else:
                # Atualiza com o novo valor de pontos_mes
                cursor.execute("UPDATE clientes SET pontos_mes = %s WHERE id = %s;", (novos_pontos, cliente_id_atualizar))
                flash("Pontuação atualizada com sucesso!", "sucesso")
            conexao.commit()

        # Ação 2: Botão rápido '+1' da tabela
        cliente_id_acao = request.form.get("cliente_id_acao")
        if cliente_id_acao:
            cursor.execute("SELECT id, nome FROM clientes WHERE id = %s;", (cliente_id_acao,))
            cliente = cursor.fetchone()
            
            if cliente:
                c_id, c_nome = cliente
                cursor.execute("SELECT data_hora FROM checkins WHERE cliente_id = %s ORDER BY data_hora DESC LIMIT 1;", (c_id,))
                ultimo_checkin = cursor.fetchone()

                agora = datetime.now()
                pode_pontuar = True

                if ultimo_checkin:
                    tempo_decorrido = agora - ultimo_checkin[0]
                    if tempo_decorrido < timedelta(hours=14):
                        pode_pontuar = False
                        horas_faltantes = 14 - (tempo_decorrido.total_seconds() / 3600)
                        flash(f"Ainda faltam {horas_faltantes:.1f}h para {c_nome} fazer novo check-in!", "erro")

                if pode_pontuar:
                    cursor.execute("INSERT INTO checkins (cliente_id, data_hora) VALUES (%s, %s);", (c_id, agora))
                    cursor.execute("UPDATE clientes SET pontos_mes = pontos_mes + 1 WHERE id = %s;", (c_id,))
                    conexao.commit()
                    flash(f"Check-in de {c_nome} registrado com sucesso! +1 ponto.", "sucesso")

        # Ação 3: Cadastro de novo cliente ou checagem pelo formulário principal
        nome_cliente = request.form.get("nome", "").strip()
        telefone = request.form.get("telefone", "").strip()
        instagram = request.form.get("instagram", "").strip().lstrip("@")

        if nome_cliente and telefone:
            cursor.execute("SELECT id, pontos_mes FROM clientes WHERE telefone = %s;", (telefone,))
            cliente = cursor.fetchone()

            if cliente:
                cliente_id, pontos_atuais = cliente
                cursor.execute("SELECT data_hora FROM checkins WHERE cliente_id = %s ORDER BY data_hora DESC LIMIT 1;", (cliente_id,))
                ultimo_checkin = cursor.fetchone()

                agora = datetime.now()
                pode_pontuar = True

                if ultimo_checkin:
                    tempo_decorrido = agora - ultimo_checkin[0]
                    if tempo_decorrido < timedelta(hours=14):
                        pode_pontuar = False
                        horas_faltantes = 14 - (tempo_decorrido.total_seconds() / 3600)
                        flash(f"Ainda faltam aproximadamente {horas_faltantes:.1f} horas para este cliente fazer um novo check-in!", "erro")

                if pode_pontuar:
                    cursor.execute("INSERT INTO checkins (cliente_id, data_hora) VALUES (%s, %s);", (cliente_id, agora))
                    if instagram:
                        cursor.execute("UPDATE clientes SET pontos_mes = pontos_mes + 1, instagram = %s WHERE id = %s;", (instagram, cliente_id))
                    else:
                        cursor.execute("UPDATE clientes SET pontos_mes = pontos_mes + 1 WHERE id = %s;", (cliente_id,))
                    conexao.commit()
                    flash(f"Check-in de {nome_cliente} registrado com sucesso! +1 ponto.", "sucesso")
            else:
                cursor.execute("""
                    INSERT INTO clientes (nome, telefone, instagram, pontos_mes) 
                    VALUES (%s, %s, %s, 1) RETURNING id;
                """, (nome_cliente, telefone, instagram if instagram else None))
                cliente_id = cursor.fetchone()[0]
                
                cursor.execute("INSERT INTO checkins (cliente_id, data_hora) VALUES (%s, %s);", (cliente_id, datetime.now()))
                conexao.commit()
                flash(f"Novo cliente {nome_cliente} cadastrado e check-in registrado!", "sucesso")

    # Sistema de busca por nome na listagem (ocultando quem tem 0 pontos)
    busca = request.args.get("busca", "").strip()
    if busca:
        cursor.execute("""
            SELECT id, nome, telefone, instagram, pontos_mes 
            FROM clientes 
            WHERE pontos_mes > 0 AND nome ILIKE %s 
            ORDER BY nome;
        """, (f"%{busca}%",))
    else:
        cursor.execute("""
            SELECT id, nome, telefone, instagram, pontos_mes 
            FROM clientes 
            WHERE pontos_mes > 0 
            ORDER BY nome;
        """)
        
    clientes = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template("admin_painel.html", clientes=clientes, busca=busca)

# 5. Logout do Admin
@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
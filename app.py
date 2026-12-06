import os
import re
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg2
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()  

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

DATABASE_URL = os.environ.get("DATABASE_URL")
ADMIN_USERNAME = "Nicolas@2027"
ADMIN_PASSWORD = "SrSnooker@2027"


def credenciais_admin_validas(usuario, senha):
    return usuario == ADMIN_USERNAME and senha == ADMIN_PASSWORD

def conectar():
    return psycopg2.connect(DATABASE_URL)

# Função para garantir que a base de dados tem as tabelas e colunas necessárias
def inicializar_banco():
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id SERIAL PRIMARY KEY,
            nome VARCHAR(150) NOT NULL,
            telefone VARCHAR(30),
            instagram VARCHAR(50),
            email VARCHAR(150) UNIQUE,
            password_hash VARCHAR(256),
            pontos_mes INT DEFAULT 0,
            ultimo_acesso TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS controle_mes (
            id INT PRIMARY KEY,
            mes_atual INT
        );
        CREATE TABLE IF NOT EXISTS checkins (
            id SERIAL PRIMARY KEY,
            cliente_id INT REFERENCES clientes(id) ON DELETE CASCADE,
            data_hora TIMESTAMP
        );
    """)
    conexao.commit()
    cursor.close()
    conexao.close()

# Executa a inicialização ao iniciar o app
with app.app_context():
    inicializar_banco()

# ==========================================
# 1. PÁGINAS PÚBLICAS E INSTITUCIONAIS
# ==========================================

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/podio")
def podio():
    conexao = conectar()
    cursor = conexao.cursor()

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
        cursor.execute("UPDATE clientes SET pontos_mes = 0;")
        cursor.execute("UPDATE controle_mes SET mes_atual = %s WHERE id = 1;", (mes_atual_sistema,))
        conexao.commit()

    busca = request.args.get("busca", "").strip()
    if busca:
        cursor.execute("""
            SELECT id, nome, instagram, pontos_mes
            FROM clientes
            WHERE pontos_mes > 0 AND nome ILIKE %s
            ORDER BY pontos_mes DESC, nome ASC
            LIMIT 10;
        """, (f"%{busca}%",))
    else:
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
    
    return render_template("podio.html", ranking=ranking, busca=busca)

@app.route("/sobre")
def sobre():
    return render_template("sobre.html")

@app.route("/bebidas")
def bebidas():
    return render_template(
        "categoria.html",
        current_page="bebidas",
        category={
            "title": "Bebidas",
            "eyebrow": "Para acompanhar a noite",
            "intro": "Uma bebida gelada, um brinde entre amigos e bons momentos ao redor da mesa.",
            "heading": "Um brinde ao seu momento",
            "description": "As bebidas fazem parte da experiência no SR Snooker Bar. Confira alguns registros e conheça as opções disponíveis durante a sua visita.",
            "note": "A disponibilidade pode variar. Consulte a equipe no bar.",
            "gallery_label": "Galeria de bebidas",
            "icon": "🥤",
            "visual_text": "Bebidas para acompanhar a conversa, a partida e cada encontro.",
            "images": [
                ("drink1.jpg", "Bebida com frutas servida no SR Snooker Bar"),
                ("drink2.jpg", "Bebida da casa em destaque no salão"),
                ("drink3.jpg", "Drink cítrico servido no bar"),
                ("drink4.jpg", "Drink amarelo com limão"),
                ("drink5.jpg", "Duas bebidas da casa"),
                ("drink6.jpg", "Bebidas servidas para compartilhar"),
                ("drink7.jpg", "Bebidas geladas servidas no SR Snooker Bar"),
                ("drink8.jpg", "Amigos com bebidas da casa"),
                ("drink9.jpg", "Drink servido no SR Snooker Bar"),
            ],
        },
    )

@app.route("/porcoes")
def porcoes():
    return render_template(
        "categoria.html",
        current_page="porcoes",
        category={
            "title": "Porções e Lanches",
            "eyebrow": "Para compartilhar ou matar a fome",
            "intro": "Porções para dividir e lanches para aproveitar entre uma partida e outra.",
            "heading": "Mais sabor para curtir a noite",
            "description": "No SR Snooker Bar, você encontra porções para compartilhar e lanches para acompanhar a conversa, a partida e os encontros com os amigos.",
            "note": "Consulte a equipe para conhecer as opções disponíveis no cardápio.",
            "gallery_label": "Galeria de lanches",
            "icon": "🍽️",
            "visual_text": "Porções para dividir e lanches para aproveitar no seu ritmo.",
            "images": [
                ("lanches1.jpg", "Lanche servido no SR Snooker Bar"),
                ("lanches2.jpg", "Lanche da casa"),
                ("lanches3.jpg", "Opção de lanche do bar"),
                ("lanches4.jpg", "Lanche preparado para compartilhar"),
                ("lanches5.jpg", "Lanche servido no salão"),
                ("lanches6.jpg", "Mais opções de lanches do SR Snooker Bar"),
            ],
        },
    )

@app.route("/narguiles")
def narguiles():
    return render_template(
        "categoria.html",
        current_page="narguiles",
        category={
            "title": "Narguilés",
            "eyebrow": "Desacelere e aproveite",
            "intro": "Um espaço para curtir a conversa, relaxar e aproveitar a noite no seu ritmo.",
            "heading": "Seu momento, sem pressa",
            "description": "No SR Snooker Bar, a experiência também inclui narguilé para quem quer aproveitar o encontro com tranquilidade e boa companhia.",
            "note": "Consulte a equipe sobre as opções e a disponibilidade.",
            "icon": "👽",
            "visual_text": "Um convite para relaxar e aproveitar a companhia.",
            "images": [],
        },
    )


# ==========================================
# 2. AUTENTICAÇÃO E PAINEL DOS CLIENTES
# ==========================================

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro_cliente():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        confirmar_senha = request.form.get("confirmar_senha", "")
        telefone = request.form.get("telefone", "").strip()
        instagram = request.form.get("instagram", "").strip().lstrip("@")

        if not nome or not email or not senha:
            flash("Preencha todos os campos obrigatórios!", "erro")
            return redirect(url_for("cadastro_cliente"))

        if senha != confirmar_senha:
            flash("As senhas não coincidem.", "erro")
            return redirect(url_for("cadastro_cliente"))

        senha_hash = generate_password_hash(senha)

        conexao = conectar()
        cursor = conexao.cursor()
        try:
            cursor.execute("""
                INSERT INTO clientes (nome, email, password_hash, telefone, instagram, pontos_mes)
                VALUES (%s, %s, %s, %s, %s, 0);
            """, (nome, email, senha_hash, telefone, instagram if instagram else None))
            conexao.commit()
            flash("Conta criada com sucesso! Faça login.", "sucesso")
            return redirect(url_for("login_cliente"))
        except psycopg2.errors.UniqueViolation:
            conexao.rollback()
            flash("Este e-mail já está cadastrado.", "erro")
        finally:
            cursor.close()
            conexao.close()

    return render_template("cadastro.html")

@app.route("/login", methods=["GET", "POST"])
def login_cliente():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")

        if credenciais_admin_validas(email, senha):
            session.pop("cliente_id", None)
            session.pop("cliente_nome", None)
            session["admin_logado"] = True
            flash("Login realizado com sucesso!", "sucesso")
            return redirect(url_for("admin_painel"))

        email = email.lower()
        conexao = conectar()
        cursor = conexao.cursor()
        cursor.execute("SELECT id, nome, password_hash FROM clientes WHERE email = %s;", (email,))
        cliente = cursor.fetchone()
        cursor.close()
        conexao.close()

        if cliente and check_password_hash(cliente[2], senha):
            session.pop("admin_logado", None)
            session["cliente_id"] = cliente[0]
            session["cliente_nome"] = cliente[1]
            
            # Atualiza o último acesso na base de dados
            conexao = conectar()
            cursor = conexao.cursor()
            cursor.execute("UPDATE clientes SET ultimo_acesso = %s WHERE id = %s;", (datetime.now(), cliente[0]))
            conexao.commit()
            cursor.close()
            conexao.close()

            flash("Login realizado com sucesso!", "sucesso")
            return redirect(url_for("painel_cliente"))
        else:
            flash("E-mail ou senha incorretos.", "erro")

    return render_template("login.html")

@app.route("/painel")
def painel_cliente():
    if "cliente_id" not in session:
        return redirect(url_for("login_cliente"))

    cliente_id = session["cliente_id"]
    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT nome, email, telefone, instagram, pontos_mes, ultimo_acesso FROM clientes WHERE id = %s;", (cliente_id,))
    cliente = cursor.fetchone()
    cursor.close()
    conexao.close()

    return render_template("painel_cliente.html", cliente=cliente)

@app.route("/logout")
def logout_cliente():
    session.pop("cliente_id", None)
    session.pop("cliente_nome", None)
    flash("Você saiu da sua conta.", "sucesso")
    return redirect(url_for("index"))


# ==========================================
# 3. PAINEL ADMINISTRATIVO (ADMIN)
# ==========================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        if credenciais_admin_validas(usuario, senha):
            session["admin_logado"] = True
            flash("Login realizado com sucesso!", "sucesso")
            return redirect(url_for("admin_painel"))
        else:
            flash("Usuário ou senha incorretos.", "erro")

    return render_template("admin_login.html")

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

    cursor.execute("""
        UPDATE clientes 
        SET pontos_mes = GREATEST(0, pontos_mes - %s) 
        WHERE id = %s 
        RETURNING pontos_mes;
    """, (quantidade, cliente_id))
    
    resultado = cursor.fetchone()
    
    if resultado and resultado[0] <= 0:
        cursor.execute("DELETE FROM clientes WHERE id = %s;", (cliente_id,))
        flash("Cliente removido por zerar os pontos!", "sucesso")
    else:
        flash("Check-in removido com sucesso!", "sucesso")

    conexao.commit()
    cursor.close()
    conexao.close()

    return redirect(url_for("admin_painel"))

@app.route("/admin/painel", methods=["GET", "POST"])
def admin_painel():
    if not session.get("admin_logado"):
        return redirect(url_for("admin_login"))

    conexao = conectar()
    cursor = conexao.cursor()

    if request.method == "POST":
        cliente_id_atualizar = request.form.get("cliente_id_atualizar")
        if cliente_id_atualizar:
            try:
                novos_pontos = int(request.form.get("pontos", 0))
            except ValueError:
                novos_pontos = 0

            if novos_pontos <= 0:
                cursor.execute("DELETE FROM clientes WHERE id = %s;", (cliente_id_atualizar,))
                flash("Cliente apagado do sistema por zerar os pontos.", "sucesso")
            else:
                cursor.execute("UPDATE clientes SET pontos_mes = %s WHERE id = %s;", (novos_pontos, cliente_id_atualizar))
                flash("Pontuação atualizada com sucesso!", "sucesso")
            conexao.commit()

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

        nome_cliente = request.form.get("nome", "").strip()
        telefone = request.form.get("telefone", "").strip()
        instagram = request.form.get("instagram", "").strip().lstrip("@")

        if nome_cliente and telefone:
            nome_normalizado = " ".join(nome_cliente.split())
            telefone_normalizado = re.sub(r"\D", "", telefone)

            if not telefone_normalizado:
                flash("Informe um telefone válido.", "erro")
            else:
                cursor.execute("""
                    SELECT id, nome FROM clientes
                    WHERE regexp_replace(COALESCE(telefone, ''), '[^0-9]', '', 'g') = %s
                    LIMIT 2;
                """, (telefone_normalizado,))
                clientes_por_telefone = cursor.fetchall()

                if len(clientes_por_telefone) > 1:
                    flash("Este telefone já está associado a mais de um cadastro. Verifique os registros.", "erro")
                elif clientes_por_telefone:
                    cliente_id, nome_cadastrado = clientes_por_telefone[0]
                    nome_cadastrado_normalizado = " ".join(nome_cadastrado.split())

                    if nome_cadastrado_normalizado.casefold() != nome_normalizado.casefold():
                        flash("Este telefone já está cadastrado para outro nome.", "erro")
                    else:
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
                        SELECT id FROM clientes
                        WHERE LOWER(REGEXP_REPLACE(TRIM(nome), '[[:space:]]+', ' ', 'g')) = LOWER(%s)
                        LIMIT 1;
                    """, (nome_normalizado,))
                    cliente_com_mesmo_nome = cursor.fetchone()

                    if cliente_com_mesmo_nome:
                        flash("Já existe um cliente cadastrado com este nome.", "erro")
                    else:
                        cursor.execute("""
                            INSERT INTO clientes (nome, telefone, instagram, pontos_mes)
                            VALUES (%s, %s, %s, 1) RETURNING id;
                        """, (nome_normalizado, telefone_normalizado, instagram if instagram else None))
                        cliente_id = cursor.fetchone()[0]

                        cursor.execute("INSERT INTO checkins (cliente_id, data_hora) VALUES (%s, %s);", (cliente_id, datetime.now()))
                        conexao.commit()
                        flash(f"Novo cliente {nome_normalizado} cadastrado e check-in registrado!", "sucesso")

    busca = request.args.get("busca", "").strip()
    if busca:
        cursor.execute("""
            SELECT id, nome, telefone, instagram, pontos_mes, ultimo_acesso 
            FROM clientes 
            WHERE pontos_mes > 0 AND nome ILIKE %s 
            ORDER BY nome;
        """, (f"%{busca}%",))
    else:
        cursor.execute("""
            SELECT id, nome, telefone, instagram, pontos_mes, ultimo_acesso 
            FROM clientes 
            WHERE pontos_mes > 0 
            ORDER BY nome;
        """)
        
    clientes = cursor.fetchall()

    cursor.close()
    conexao.close()

    return render_template("admin_painel.html", clientes=clientes, busca=busca)

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logado", None)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
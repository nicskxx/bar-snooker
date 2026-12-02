import psycopg2


DATABASE_URL = "postgresql://neondb_owner:npg_aQBjFd7ngz2l@ep-bold-salad-bdezn28o-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

def conectar():
    return psycopg2.connect(DATABASE_URL)

def criar_tabelas():
    conexao = conectar()
    cursor = conexao.cursor()

    # 1. Tabela de Clientes (Jogadores do ranking)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id SERIAL PRIMARY KEY,
            nome VARCHAR(100) NOT NULL,
            telefone VARCHAR(20) UNIQUE NOT NULL,
            pontos_mes INT DEFAULT 0,
            criado_em TIMESTAMP DEFAULT NOW()
        );
    """)

    # 2. Tabela de Check-ins (Guarda data/hora para validar as 14 horas)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS checkins (
            id SERIAL PRIMARY KEY,
            cliente_id INT REFERENCES clientes(id) ON DELETE CASCADE,
            data_hora TIMESTAMP DEFAULT NOW()
        );
    """)

    # 3. Tabela de Administradores
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS administradores (
            id SERIAL PRIMARY KEY,
            usuario VARCHAR(50) UNIQUE NOT NULL,
            senha_hash VARCHAR(255) NOT NULL
        );
    """)

    conexao.commit()
    cursor.close()
    conexao.close()
    print("Tabelas criadas com sucesso no Neon!")

if __name__ == "__main__":
    criar_tabelas()
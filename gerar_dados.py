#===========================================================
#GERADOR DE BASES DE CLIENTES
#Usaremos: Numpy, Pandas, CSV
#===========================================================

import pandas as pd
import numpy as np

def gerar(qtd=1000, arquivo="clientes.csv"):
    """Gerar a base ficticia de clientes de seguro auto"""
    np.random.seed(42) #garante que todos da turma tenham os mesmos dados

    df=pd.DataFrame({
        "cliente":[f"Cliente_{i}" for i in range(1, qtd +1 )],
        "idade": np.random.randint(18, 80, qtd),
        "veiculo": np.random.randint(20000,300000, qtd),
        "sinistros": np.random.poisson(1.2, qtd),
        "tempo_habilitacao": np.random.randint(1,50, qtd)
    })

# formula SIMPLIFCADA (versão instrutor) de princing (tarifação)
    df["premio"] = (
        500
    + df["idade"] * 15
    + df["sinistros"] * 500
    + df["veiculo"] * 0.02
    ).round(2)

    df.to_csv(arquivo, index=False)
    return df

if __name__ == "__main__":
    df = gerar()
    print(f"clientes.csv gerado com {len(df)} clientes.")
    print(df.head())
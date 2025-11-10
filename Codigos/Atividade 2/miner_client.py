import grpc
import miner_pb2
import miner_pb2_grpc
import concurrent.futures
import hashlib
import threading
import time
from tabulate import tabulate
import os

def miner_worker(start_index, step, difficulty, stop_event):
    i = start_index
    while not stop_event.is_set():
        s = f"sol{i}"
        h = bin(int(hashlib.sha1(s.encode()).hexdigest(), 16))[2:].zfill(160)
        if h.startswith("0" * difficulty):
            return s
        i += step
    return None

def mine_solution_parallel(difficulty, workers=4, timeout=None):
    stop_event = threading.Event()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(miner_worker, w, workers, difficulty, stop_event) for w in range(workers)]
        try:
            done, _ = concurrent.futures.wait(futures, timeout=timeout, return_when=concurrent.futures.FIRST_COMPLETED)
            for f in done:
                result = f.result()
                if result:
                    stop_event.set()
                    return result
        except KeyboardInterrupt:
            stop_event.set()
            return None
    return None

def run():
    with grpc.insecure_channel('localhost:50052') as channel:
        stub = miner_pb2_grpc.MinerStub(channel)


        while True:
            try:
                clientID = int(input("Digite seu ClientID (inteiro): ").strip())
            except ValueError:
                print("ClientID inválido! Tente novamente.")
                continue

            resp = stub.registerClientID(miner_pb2.TransactionID(id=clientID))
            if resp.status == 1:
                print("ClientID registrado com sucesso.")
                break
            else:
                print("ClientID já em uso! Escolha outro.")

        while True:
            os.system("clear")
            print("\n--- Menu Minerador ---")
            print("1. getTransactionID")
            print("2. getChallenge")
            print("3. getTransactionStatus")
            print("4. getWinner")
            print("5. getSolution")
            print("6. Mine")
            print("7. Listar transações")
            print("8. Sair")
            op = input("Escolha a opção: ").strip()

            if op == "8":
                print(f"Encerrando a sessão...")
                break

            try:
                if op == "1":
                    tx = stub.getTransactionID(miner_pb2.Empty())
                    print(f"TransactionID atual: {tx.id}")

                elif op == "2":
                    tid = int(input("TransactionID: ").strip())
                    ch = stub.getChallenge(miner_pb2.TransactionID(id=tid))
                    print(f"Desafio (dificuldade): {ch.difficulty}")

                elif op == "3":
                    tid = int(input("TransactionID: ").strip())
                    st = stub.getTransactionStatus(miner_pb2.TransactionID(id=tid))
                    print(f"Status: {st.status}  (1=pendente, 0=resolvido, -1=invalido)")

                elif op == "4":
                    tid = int(input("TransactionID: ").strip())
                    w = stub.getWinner(miner_pb2.TransactionID(id=tid))
                    print(f"ID do Vencedor: {w.clientID}  (0 = sem vencedor, -1 = inválido)")

                elif op == "5":
                    tid = int(input("TransactionID: ").strip())
                    sol = stub.getSolution(miner_pb2.TransactionID(id=tid))
                    print(f"Status: {sol.status}, Solução: {sol.solution}, Desafio: {sol.difficulty}")

                elif op == "6":
                    tx = stub.getTransactionID(miner_pb2.Empty())
                    ch = stub.getChallenge(tx)
                    print(f"Minerando desafio tx={tx.id} com dificuldade {ch.difficulty}...")

                    if ch.difficulty <= 0:
                        print("Dificuldade inválida.")
                        continue

                    solution = mine_solution_parallel(ch.difficulty, workers=4, timeout=30)
                    if not solution:
                        print("Nenhuma solução encontrada.")
                        continue

                    print(f"Solução encontrada: {solution}")
                    result = stub.submitChallenge(miner_pb2.Submission(
                        transactionID=tx.id,
                        clientID=clientID,
                        solution=solution
                    ))
                    print(f"Resultado da submissão: {result.result} (1=OK, 0=Inválida, 2=Já resolvido, -1=ID inválido)")

                elif op == "7":
                    txs = stub.getAllTransactions(miner_pb2.Empty())
                    data = [
                        [tx.txid, tx.difficulty, tx.solution, tx.winner]
                        for tx in txs.transactions
                    ]
                    headers = ["txid", "desafio", "solução", "vencedor"]
                    print("\n--- Transações Atuais ---")
                    print(tabulate(data, headers=headers, tablefmt="grid"))
                else:
                    print("Opção inválida.")
                input("\nPressione Enter para voltar ao menu...")
                os.system("clear")
            except ValueError:
                print("Entrada inválida.")

if __name__ == '__main__':
    run()
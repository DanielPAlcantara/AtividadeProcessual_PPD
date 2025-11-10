import grpc
from concurrent import futures
import hashlib
import random
import time
import threading
import pandas as pd
import miner_pb2
import miner_pb2_grpc

class MinerServicer(miner_pb2_grpc.MinerServicer):
    def __init__(self):
        self.lock = threading.Lock()
        self.transactions = pd.DataFrame(columns=["txid", "challenge", "solution", "winner"])
        self.current_id = 0
        self.generate_new_challenge()
        self.registered_ids = set()

    def generate_new_challenge(self):
        difficulty = random.randint(1, 20)
        txid = self.current_id
        new_tx = {
            "txid": txid,
            "challenge": difficulty,
            "solution": "",
            "winner": -1
        }
        self.transactions = pd.concat([self.transactions, pd.DataFrame([new_tx])], ignore_index=True)
        print(f"Gerado desafio: tx={txid}, challenge={difficulty}")
    
    def registerClientID(self, request, context):
        with self.lock:
            if request.id in self.registered_ids:
                return miner_pb2.RegisterResponse(status=0) 
            self.registered_ids.add(request.id)
            print(f"ClientID registrado: {request.id}")
            return miner_pb2.RegisterResponse(status=1) 

    def getTransactionID(self, request, context):
        with self.lock:
            return miner_pb2.TransactionID(id=self.current_id)

    def getChallenge(self, request, context):
        tx = self.transactions[self.transactions["txid"] == request.id]
        if not tx.empty:
            return miner_pb2.Challenge(difficulty=int(tx.iloc[0]["challenge"]))
        return miner_pb2.Challenge(difficulty=-1)

    def getTransactionStatus(self, request, context):
        tx = self.transactions[self.transactions["txid"] == request.id]
        if not tx.empty:
            winner = int(tx.iloc[0]["winner"])
            return miner_pb2.Status(status=1 if winner == -1 else 0)
        return miner_pb2.Status(status=-1)

    def submitChallenge(self, request, context):
        with self.lock:
            tx_index = self.transactions.index[self.transactions["txid"] == request.transactionID]
            if tx_index.empty:
                return miner_pb2.SubmitResult(result=-1)

            idx = tx_index[0]
            tx = self.transactions.loc[idx]

            if tx["winner"] != -1:
                return miner_pb2.SubmitResult(result=2)

            hash_val = bin(int(hashlib.sha1(request.solution.encode()).hexdigest(), 16))[2:].zfill(160)
            if hash_val.startswith("0" * int(tx["challenge"])):
                self.transactions.at[idx, "solution"] = request.solution
                self.transactions.at[idx, "winner"] = request.clientID
                print(f"Transação {request.transactionID} resolvida pelo client {request.clientID} com solução {request.solution}")
                self.current_id += 1
                self.generate_new_challenge()
                return miner_pb2.SubmitResult(result=1)
            else:
                return miner_pb2.SubmitResult(result=0)

    def getWinner(self, request, context):
        tx = self.transactions[self.transactions["txid"] == request.id]
        if not tx.empty:
            winner = int(tx.iloc[0]["winner"])
            return miner_pb2.Winner(clientID=0 if winner == -1 else winner)
        return miner_pb2.Winner(clientID=-1)

    def getSolution(self, request, context):
        tx = self.transactions[self.transactions["txid"] == request.id]
        if not tx.empty:
            row = tx.iloc[0]
            return miner_pb2.Solution(
                status=1 if row["winner"] == -1 else 0,
                solution=row["solution"],
                difficulty=int(row["challenge"])
            )
        return miner_pb2.Solution(status=-1, solution="", difficulty=-1)
    
    def getAllTransactions(self, request, context):
        with self.lock:
            tx_list = []
            for _, row in self.transactions.iterrows():
                tx = miner_pb2.Transaction(
                    txid=int(row["txid"]),
                    difficulty=int(row["challenge"]),
                    solution=row["solution"],
                    winner=int(row["winner"])
                )
                tx_list.append(tx)
            return miner_pb2.TransactionList(transactions=tx_list)


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    miner_pb2_grpc.add_MinerServicer_to_server(MinerServicer(), server)
    server.add_insecure_port('[::]:50052')
    server.start()
    print("Servidor de mineração rodando na porta 50052...")
    try:
        while True:
            time.sleep(60*60*24)
    except KeyboardInterrupt:
        print("Servidor finalizando...")
        server.stop(0)

if __name__ == '__main__':
    serve()
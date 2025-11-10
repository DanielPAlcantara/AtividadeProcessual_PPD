import grpc
import grpcCalc_pb2
import grpcCalc_pb2_grpc
import pybreaker
import os

breaker = pybreaker.CircuitBreaker(fail_max=2, reset_timeout=2)

@breaker
def connect():
    channel = grpc.insecure_channel('localhost:8080')
    client = grpcCalc_pb2_grpc.apiStub(channel)

    while True:
        print("\nEscolha a operação:")
        print("1. Soma")
        print("2. Subtração")
        print("3. Multiplicação")
        print("4. Divisão")
        print("5. Sair")

        choice = input("Opção: ")
        if choice == '5':
            print(f"Encerrando a sessão...")
            break

        try:
            if choice == '1':
                x = float(input("Entre com o primeiro número: "))
                y = float(input("Entre com o segundo número: "))
                args = grpcCalc_pb2.args(numOne=x, numTwo=y)
                res = client.add(args)
            elif choice == '2':
                x = float(input("Entre com o primeiro número: "))
                y = float(input("Entre com o segundo número: "))
                args = grpcCalc_pb2.args(numOne=x, numTwo=y)
                res = client.subtract(args)
            elif choice == '3':
                x = float(input("Entre com o primeiro número: "))
                y = float(input("Entre com o segundo número: "))
                args = grpcCalc_pb2.args(numOne=x, numTwo=y)
                res = client.multiply(args)
            elif choice == '4':
                x = float(input("Entre com o primeiro número: "))
                y = 0
                while y==0:
                    y = float(input("Entre com o segundo número: "))
                    if y == 0:
                        print("Não é possível dividir por zero.")
                args = grpcCalc_pb2.args(numOne=x, numTwo=y)
                res = client.divide(args)
            else:
                print("Opção inválida.")
                input("\nPressione Enter para voltar ao menu...")
                os.system("clear")
                continue

            print(f"Resultado: {res.num:.2f}")
            input("\nPressione Enter para voltar ao menu...")
            os.system("clear")

        except pybreaker.CircuitBreakerError:
            print("Erro de circuito: servidor indisponível.")

if __name__ == '__main__':
    connect()
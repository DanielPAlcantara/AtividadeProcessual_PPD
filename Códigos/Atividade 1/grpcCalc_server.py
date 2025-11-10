import grpc
from concurrent import futures
import grpcCalc_pb2
import grpcCalc_pb2_grpc

class CalculatorServicer(grpcCalc_pb2_grpc.apiServicer):
    def add(self, request, context):
        return grpcCalc_pb2.result(num=(request.numOne + request.numTwo))

    def subtract(self, request, context):
        return grpcCalc_pb2.result(num=(request.numOne - request.numTwo))

    def multiply(self, request, context):
        return grpcCalc_pb2.result(num=(request.numOne * request.numTwo))

    def divide(self, request, context):
        return grpcCalc_pb2.result(num=(request.numOne / request.numTwo))

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    grpcCalc_pb2_grpc.add_apiServicer_to_server(CalculatorServicer(), server)
    server.add_insecure_port('[::]:8080')
    server.start()
    print("Servidor gRPC rodando na porta 8080...")
    server.wait_for_termination()

if __name__ == '__main__':
    serve()
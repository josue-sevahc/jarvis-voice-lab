"""Network denial scoped to the launched Python worker, never host networking."""
import socket
def denied(*args,**kwargs):raise RuntimeError('JVL offline proof: network operation denied')
socket.socket.connect=denied
socket.socket.connect_ex=denied
socket.create_connection=denied

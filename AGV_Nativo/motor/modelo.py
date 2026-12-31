"""MDP de almacén. Sin dependencias externas. Coordenadas (x, y), origen suroeste."""
import random
from collections import deque, defaultdict

INICIO = (0, 0, 0)
RECOGIDA, ENTREGA = (2, 1), (8, 5)
ESTANTES = {(x,y) for x in (1, 3, 5, 7) for y in (1, 2, 4, 5)}
LIBRES = {(x,y) for x in range(9) for y in range(7)} - ESTANTES
ACCIONES = ('Norte', 'Este', 'Sur', 'Oeste')
DELTA = ((0,1), (1,0), (0,-1), (-1,0))
LIMITE = 100

def vecino(pos,a):
    return pos[0]+DELTA[a][0], pos[1]+DELTA[a][1]

def distancias(meta):
    """Búsqueda en anchura para calcular la señal de progreso, no la acción."""
    cola = deque([meta])
    d = {meta:0}
    while cola:
        celda = cola.popleft()
        for a in range(4):
            v = vecino(celda,a)
            if v in LIBRES and v not in d:
                d[v] = d[celda]+1
                cola.append(v)
    return d

DIST = [distancias(RECOGIDA), distancias(ENTREGA)]
def sensores(s):
    return tuple(int(vecino(s,a) not in LIBRES) for a in range(4))

COSTE, FACTOR, CASTIGO, PREMIO_P, PREMIO_E = -.10, .25, -2., 10., 25.
ALFA, GAMMA = .20, .95

def calcular(s,a):
    """El progreso se mide contra el objetivo previo, incluso al recoger."""
    pos,carga = s[:2],s[2]
    intento = vecino(pos,a)
    bloqueo = intento not in LIBRES
    destino = pos if bloqueo else intento
    antes,despues = DIST[carga][pos],DIST[carga][destino]
    recoge = not bloqueo and not carga and destino == RECOGIDA
    fin = not bloqueo and bool(carga) and destino == ENTREGA
    detalle = dict(meta=str(ENTREGA if carga else RECOGIDA), intento=str(intento),
                   obstaculo=('estante' if intento in ESTANTES else 'limite del mapa') if bloqueo else 'libre',
                   d_antes=antes,d_despues=despues,coste=COSTE,progreso=FACTOR*(antes-despues),
                   castigo=CASTIGO if bloqueo else 0., recogida=PREMIO_P if recoge else 0.,
                   entrega=PREMIO_E if fin else 0.)
    r = round(sum(detalle[k] for k in ('coste','progreso','castigo','recogida','entrega')),2)
    evento = ('Bloqueo' if bloqueo else 'Recogida' if recoge else 'Entrega' if fin
              else 'Avance' if antes>despues else 'Desvío')
    return (*destino,int(carga or recoge)),r,evento,fin,detalle

def paso(s,a):
    return calcular(s,a)[:4]

def entrenar(semilla=2026, episodios=2000, registrar=None):
    rng = random.Random(semilla)
    q = defaultdict(lambda:[0.0]*4)
    for i in range(episodios):
        s = INICIO
        epsilon = max(.05, 1-i/1500)
        for t in range(1,LIMITE+1):
            explora = rng.random()<epsilon
            a = rng.randrange(4) if explora else q[s].index(max(q[s]))
            nuevo,r,evento,fin,d = calcular(s,a)
            maxq = 0. if fin else max(q[nuevo])
            objetivo = r + GAMMA*maxq
            previo = q[s][a]
            error = objetivo-previo
            q[s][a] += ALFA*error
            if registrar:
                registrar(dict(episodio=i+1,paso=t,estado=str(s),accion=ACCIONES[a],
                    siguiente=str(nuevo),evento=evento,explora=explora,epsilon=epsilon,
                    alfa=ALFA,gamma=GAMMA,r=r,Q_previo=previo,max_futuro=maxq,
                    objetivo=objetivo,error_TD=error,Q_nuevo=q[s][a],terminal=fin,**d))
            s = nuevo
            if fin: break
    return q

def episodio(semilla,q=None,limite=LIMITE):
    rng = random.Random(semilla)
    s,ret = INICIO,0
    for t in range(1,limite+1):
        a = rng.randrange(4) if q is None else q[s].index(max(q[s]))
        nuevo,r,evento,fin = paso(s,a)
        ret = round(ret+r,2)
        yield dict(t=t,x=s[0],y=s[1],carga=s[2],NESO=''.join(map(str,sensores(s))),
                   accion=ACCIONES[a],x2=nuevo[0],y2=nuevo[1],carga2=nuevo[2],
                   evento=evento,r=r,G=ret,fin=fin,truncado=t==limite and not fin)
        s = nuevo
        if fin: break

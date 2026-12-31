"""AGV-01 • controlador para Webots R2027a y Robot Window."""
import base64, csv, json, math
from datetime import datetime
from pathlib import Path
from controller import Supervisor
from modelo import ACCIONES, episodio
from registro import Registro

robot=Supervisor()
ms=int(robot.getBasicTimeStep())
pos=robot.getSelf().getField('translation')
rot=robot.getSelf().getField('rotation')
paquete=robot.getFromDef('PAQUETE').getField('translation')
robot.getDevice('frontal').enable(4*ms)
perfiles={'E1':('R',9),'E2':('R',42),'QL':('Q',2026)}
base=Path(__file__).resolve().parents[1]/'resultados'
velocidad=1.0

registro=None
archivo=None
actual=None
hist=[]
estado='Listo'
progreso=0
ang=0
pendiente=None
def poner(x,y,carga):
    pos.setSFVec3f([float(x)-4,float(y)-3,0.])
    paquete.setSFVec3f([float(x)-4,float(y)-3,.51] if carga else [-2.,-2.,.21])

def etiqueta(i,texto,color=0xffffff):
    robot.setLabel(i,texto,.018,.02+i*.044,.035,color,0,'Arial')

def enviar(error=''):
    j=hist[-1] if hist else {}
    data=dict(estado=estado,actual=actual,vel=velocidad,
              total=[h['G'] for h in hist],j=j,bloqueos=sum(h['evento']=='Bloqueo' for h in hist),
              error=error)
    # Mensaje ASCII para evitar escapes de JSON anidados y longitudes UTF-8.
    robot.wwiSendText('agv.'+base64.b64encode(json.dumps(data,separators=(',',':')).encode()).decode())

def cerrar():
    global archivo
    if registro and not registro.log.closed:registro.log.close()
    if archivo:
        archivo.close()
        archivo=None

def iniciar(config):
    global registro,actual,estado,hist,archivo,serie,escritor,ang,pendiente,progreso
    cerrar()
    actual=config
    clave,politica,sem,limite=config
    base.mkdir(exist_ok=True)
    ruta=base/(datetime.now().strftime('%Y%m%d_%H%M%S_%f')+f'_{clave}_{sem}.csv')
    archivo=ruta.open('w',newline='',encoding='utf-8-sig')
    registro=Registro(ruta,clave,sem,limite)
    serie=episodio(sem,registro.q,limite)
    escritor=None
    hist=[]
    ang=progreso=0.
    pendiente=None
    poner(0,0,False)
    rot.setSFRotation([0.,0.,1.,0.])
    estado='En marcha'
    etiqueta(0,f'AGV-01   |   {clave}   |   Semilla {sem}',0x58e3c6)
    etiqueta(1,'Objetivo: recogida (2, 1)')
    etiqueta(2,'Paso 0   |   Retorno 0')

def avanzar():
    global pendiente,progreso,ang,escritor,estado
    if pendiente is None:
        pendiente=next(serie)
        progreso=0
    j=pendiente
    objetivo=[math.pi/2,0.,-math.pi/2,math.pi][ACCIONES.index(j['accion'])]
    giro=(objetivo-ang+math.pi)%(2*math.pi)-math.pi
    progreso+=velocidad
    rot.setSFRotation([0.,0.,1.,ang+giro*min(1,progreso/8)])
    u=max(0,min(1,(progreso-8)/16))
    poner(j['x']+(j['x2']-j['x'])*u,j['y']+(j['y2']-j['y'])*u,j['carga'] or (u==1 and j['carga2']))
    if progreso<30:return
    ang=objetivo
    hist.append(j)
    pendiente=None
    detalle=registro.paso(j)
    if not escritor:
        escritor=csv.DictWriter(archivo,fieldnames=[*j,*detalle,'politica','semilla','limite'],delimiter=';')
        escritor.writeheader()
    escritor.writerow(dict(j,**detalle,politica=actual[1],semilla=actual[2],limite=actual[3]))
    archivo.flush()
    etiqueta(1,f"Paso {j['t']}   |   {j['accion']}   |   {j['evento']}")
    etiqueta(2,f"r {j['r']:+.2f}   |   G {j['G']:.2f}",0xffbd60 if j['r']<0 else 0x76ffd9)
    if j['fin'] or j['truncado']:
        registro.resumen(hist)
        estado='Entrega' if j['fin'] else 'Límite'
        cerrar()
    enviar()

def ejecutar(clave):
    """El perfil lo determina exclusivamente el controlador elegido en Webots."""
    politica,semilla=perfiles[clave]
    iniciar((clave,politica,semilla,100))
    enviar()
    espera=round(2000/ms)
    try:
        while robot.step(ms)!=-1:
            while True:
                msg=robot.wwiReceiveText()
                if not msg:break
                if msg in ('AGV:sync','init robot window'):enviar()
            if espera:
                espera-=1
            elif estado=='En marcha':
                avanzar()
                if estado!='En marcha':
                    etiqueta(1,f"{estado}   |   {len(hist)} pasos   |   {sum(h['evento']=='Bloqueo' for h in hist)} bloqueos")
    finally:
        cerrar()

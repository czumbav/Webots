"""Comprueba la estructura del proyecto y las transiciones sin abrir Webots."""
import sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'motor'))
from modelo import *
print('Python:',sys.executable,sys.version)
m=(BASE/'worlds/Almacen.wbt').read_text(encoding='utf8')
assert 'window "panel_agv"' in m and (BASE/"plugins/robot_windows/panel_agv/panel_agv.html").is_file()
assert m.startswith('#VRML_SIM R2027a') and m.count('{')==m.count('}')
assert all(k in m for k in ('DEF PAQUETE Pose','supervisor TRUE','name "frontal"'))
assert any(f'controller "{k}"' in m for k in ('agente_aleatorio_E1','agente_aleatorio_E2','agente_qlearning'))
for nombre in ['agente_aleatorio_E1','agente_aleatorio_E2','agente_qlearning']:
    archivo=BASE/'controllers'/nombre/(nombre+'.py')
    compile(archivo.read_text(encoding='utf8'),str(archivo),'exec')
source=BASE/'motor/operador.py'
compile(source.read_text(encoding='utf8'),str(source),'exec')
assert len(DIST[0])==47==len(DIST[1])
for pos in LIBRES:
    for carga in [0,1]:
        s=(*pos,carga)
        for a in range(4):
            s2,r,evento,fin=paso(s,a)
            assert s2[:2] in LIBRES and s2[2]>=carga
            assert (evento=='Bloqueo')==bool(sensores(s)[a])
            assert fin==(s2[:2]==ENTREGA and carga==1 and evento!='Bloqueo')
for sem,q,t,ret in [(9,None,68,-30.55),(42,None,100,-76.75),(2026,entrenar(),13,36.95)]:
    f=list(episodio(sem,q))
    assert len(f)==t and f[-1]['G']==ret
    print(sem, t,'pasos, retorno',ret)
print('OK. Estructura y modelo verificados. Abre worlds/Almacen.wbt en Webots para comprobar la vista 3D.')

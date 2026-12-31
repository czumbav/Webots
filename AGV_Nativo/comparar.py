"""Ejecutar desde PowerShell con py -3 comparar.py"""
import sys,csv,statistics
from datetime import datetime
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'motor'))
from modelo import episodio, entrenar, LIBRES, DIST, RECOGIDA, INICIO, paso
assert len(LIBRES)==len(DIST[0])==len(DIST[1])==47
assert paso(INICIO,3)[1]==-2.1 and paso((2,0,0),0)[1]==10.15
assert paso((8,4,1),0)[1]==25.15
out=BASE/'resultados'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
out.mkdir(parents=True)
with (out/'evaluacion.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['politica','semilla','pasos','bloqueos','recogida','entrega','retorno'])
    for nombre in ['Aleatoria','Q-learning']:
        resumen=[]
        for k in range(50):
            q=None if nombre=='Aleatoria' else entrenar(semilla=2026+k)
            sem=k if q is None else 2026+k
            serie=list(episodio(sem,q))
            ultima=serie[-1]
            r=[len(serie),sum(j['evento']=='Bloqueo' for j in serie),ultima['carga2'],int(ultima['fin']),ultima['G']]
            resumen.append(r)
            w.writerow([nombre,sem,*r])
            if sem in (9,42,2026):
                with (out/f'traza_{sem}.csv').open('w',newline='',encoding='utf-8-sig') as dest:
                    wr=csv.DictWriter(dest,fieldnames=serie[0].keys(),delimiter=';')
                    wr.writeheader();wr.writerows(serie)
        print(nombre,' | medias de pasos, bloqueos, recogida, entrega y retorno')
        print([round(statistics.mean(col),3) for col in zip(*resumen)])
print(out)

"""Presentación de las trazas de Webots en texto de ancho fijo."""
from modelo import ACCIONES, ALFA, GAMMA, FACTOR

ANCHO = 74
NOMBRES = ('Coste del paso','Progreso','Penalización','Recogida','Entrega')
CLAVES = ('coste','progreso','castigo','recogida','entrega')

def numero(n, dec=2, signo=True):
    if round(n,dec)==0:
        n=0.
    return format(n,('+' if signo and n>0 else '')+f'.{dec}f').replace('.',',')

def titulo(texto):
    return (' '+texto+' ').center(ANCHO,'=')

def tabla(anchos, cabecera, filas):
    def linea(fila):
        return ' | '.join(f'{str(v):{">" if n<0 else "<"}{abs(n)}}' for n,v in zip(anchos,fila)).rstrip()
    return [linea(cabecera),'-+-'.join('-'*abs(n) for n in anchos),*(linea(f) for f in filas)]

def razon(j,d):
    if j['evento']=='Bloqueo':
        causa='una estantería' if d['obstaculo']=='estante' else 'el límite del mapa'
        return f"Intentó ir a {d['intento']}. Lo detuvo {causa}."
    return {'Recogida':'Paquete recogido. El siguiente objetivo es el despacho (8, 5).',
            'Entrega':'Pedido entregado. El episodio termina con éxito.',
            'Avance':'Se acercó una celda al objetivo por un pasillo libre.',
            'Desvío':'Se alejó una celda del objetivo por un pasillo libre.'}[j['evento']]

def paso_detallado(clave,limite,j,d,q):
    accion=j['accion']
    origen=(j['x'],j['y'])
    final=(j['x2'],j['y2'])
    carga='a bordo' if j['carga2'] else 'pendiente'
    if j['fin']:carga='entregada'
    meta='Despacho' if j['carga'] else 'Recogida'
    prev=j['G']-j['r']
    lineas=['',titulo(f"{clave}   |   PASO {j['t']:03d}/{limite}   |   {accion.upper()}   |   {j['evento'].upper()}"),
            f"Posición {origen} -> {final} | Meta {meta.lower()} {d['meta']} | Carga {carga}",
            razon(j,d)]
    tipo='Probabilidad' if q is None else 'Valor Q'
    valores=['25 %']*4 if q is None else [numero(v,4,False) for v in q]
    lineas+=tabla([14,-12,-12,-12,-12],['Decisión',*ACCIONES],
                  [(tipo,*valores),('Paso libre',*['No' if v=='1' else 'Sí' for v in j['NESO']])])
    lineas.append(f"Progreso = 0,25 x ({d['d_antes']} - {d['d_despues']}) = {numero(d['progreso'])}   |   "+('Sorteo uniforme' if q is None else 'Mayor valor Q'))
    lineas+=tabla([-14,-10,-13,-10,-10],NOMBRES,[[numero(d[k]) for k in CLAVES]])
    lineas.append(f"RECOMPENSA {numero(j['r']):>7}   |   RETORNO {numero(prev):>7} + ({numero(j['r'])}) = {numero(j['G'])}")
    if j['truncado']:lineas.append('Se agotaron los pasos disponibles sin completar la entrega.')
    return lineas

def fila_compacta(j,encabezado):
    t=tabla([4,9,7,9,10,-9,-9],['Paso','Origen','Acción','Destino','Evento','Recomp. r','Retorno'],
        [[j['t'],(j['x'],j['y']),j['accion'],(j['x2'],j['y2']),j['evento'],numero(j['r']),numero(j['G'])]])
    return t if encabezado else t[-1:]

def entrenamiento(d):
    def n(k):return numero(d[k],6,False)
    modo='Exploración' if d['explora'] else 'Explotación'
    filas=[('Objetivo TD',f"{numero(d['r'])} + {GAMMA:.2f} x {n('max_futuro')}".replace('.',','),n('objetivo')),
           ('Error TD',f"{n('objetivo')} - ({n('Q_previo')})",n('error_TD')),
           ('Q actualizado',f"{n('Q_previo')} + {ALFA:.2f} x ({n('error_TD')})".replace('.',','),n('Q_nuevo'))]
    return ['',titulo(f"ENTRENAMIENTO QL   |   EPISODIO {d['episodio']:04d}/2000   |   PASO {d['paso']:03d}"),
            f"{modo}   |   Épsilon {numero(d['epsilon'],4,False)}   |   {d['accion']}   |   {d['evento']}",
            f"Estado {d['estado']} -> {d['siguiente']}   |   Recompensa {numero(d['r'])}",
            *tabla([17,37,-14],['Actualización','Operación','Resultado'],filas)]

def resumen(clave,hist,totales):
    j=hist[-1]
    fin='Entrega completada' if j['fin'] else 'Límite sin entrega'
    bloqueos=sum(h['evento']=='Bloqueo' for h in hist)
    return ['',titulo(f'{clave}   |   RESUMEN DEL EPISODIO   |   {fin.upper()}'),
            f"Pasos {len(hist)}   |   Movimientos válidos {len(hist)-bloqueos}   |   Bloqueos {bloqueos}",
            *tabla([19,-12,-14],['Componente','Aplicaciones','Total'],
                [(nombre,sum(h['evento']!='Bloqueo' if k=='progreso' else
                    (True if k=='coste' else h['evento']=={'castigo':'Bloqueo','recogida':'Recogida','entrega':'Entrega'}[k])
                    for h in hist),numero(totales[k])) for nombre,k in zip(NOMBRES,CLAVES)]),
            f"RETORNO FINAL  {numero(j['G'])}   |   Promedio por paso  {numero(j['G']/len(hist),3)}",'='*ANCHO]


def tabla_ancha(clave,j,d,q,encabezado):
    # El primer campo queda alineado aunque la consola quite espacios iniciales.
    evento = j['evento']
    if evento == 'Bloqueo':
        evento = 'Bloqueo: estante' if d['obstaculo']=='estante' else 'Bloqueo: borde'
    carga = 'Entregada' if j['fin'] else ('A bordo' if j['carga2'] else 'Sin carga')
    dato = '25 %' if q is None else numero(q[ACCIONES.index(j['accion'])],4,False)
    nombres = ['Paso','Origen','Acción','Destino','Resultado','Carga','Prob.' if q is None else 'Q elegido',
               'Distancia','Coste','Progreso','Castigo','Bono','Recompensa','Retorno']
    fila = [f"{j['t']:03d}",(j['x'],j['y']),j['accion'],(j['x2'],j['y2']),evento,carga,dato,
            f"{d['d_antes']} -> {d['d_despues']}",numero(d['coste']),numero(d['progreso']),
            numero(d['castigo']),numero(d['recogida']+d['entrega']),numero(j['r']),numero(j['G'])]
    tabla_paso = tabla([4,7,7,7,17,10,-9,9,-7,-8,-8,-7,-10,-9],nombres,[fila])
    return tabla_paso if encabezado else tabla_paso[-1:]

def resumen_corto(clave,hist,totales):
    j=hist[-1]
    n=sum(h['evento']=='Bloqueo' for h in hist)
    return ['-'*100, f"{clave} | {'Entrega completada' if j['fin'] else 'Límite de pasos'} | Pasos {len(hist)} | Movimientos {len(hist)-n} | Bloqueos {n} | Retorno {numero(j['G'])}",
            '   |   '.join(f'{nombre} {numero(totales[k])}' for nombre,k in zip(NOMBRES,CLAVES))]

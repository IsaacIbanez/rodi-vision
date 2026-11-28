// Respuestas REALES del backend grabadas el 2026-11-28 17:05 para el modo demo sin red (T-019).
// Flancos: data/propio/nivel2/didac_01.jpg, didac_03.jpg, didac_05.jpg, didac_10.jpg · N5: data/rodi/nivel5/elisenda.mp4 · N3: valores de ejemplo (aún sin fotos reales válidas).
// Regenerar: ver app/src/demo/README.md.
/* eslint-disable */
export const GRABADO = {
 "grabado": "2026-11-28 17:05",
 "flancos": [
  {
   "ancho_mm": 205,
   "perfil_pct": 55,
   "construccion": "R",
   "llanta_pulgadas": 16,
   "indice_carga": 91,
   "carga_kg": 615,
   "codigo_velocidad": "V",
   "velocidad_kmh": 240,
   "dot": {
    "semana": 28,
    "anyo": 2026,
    "edad_anyos": 0
   },
   "texto_leido": "DOT FTWC 17A 2826 BELESS 205/55 R16 91V · fecha 2826",
   "confianza": 0.94,
   "origen": "auto",
   "avisos": [],
   "dot_completo": null,
   "dot_fecha": "2826",
   "lecturas": 1,
   "acuerdo": {
    "medida": "uno",
    "servicio": "uno",
    "dot": "uno"
   },
   "motor_usado": "local",
   "coste_estimado_eur": 0.0,
   "tiempo_s": 44.8
  },
  {
   "ancho_mm": 225,
   "perfil_pct": 50,
   "construccion": "R",
   "llanta_pulgadas": 17,
   "indice_carga": 98,
   "carga_kg": 750,
   "codigo_velocidad": "Y",
   "velocidad_kmh": 300,
   "dot": null,
   "texto_leido": "225/50R17 98Y",
   "confianza": 0.62,
   "origen": "auto",
   "avisos": [
    "No se ha podido leer la fecha DOT: introdúcelo a mano",
    "Lectura dudosa: No se visualiza de forma completa el código DOT ni la fecha de fabricación en el área visible."
   ],
   "dot_completo": null,
   "dot_fecha": null,
   "marca_modelo": "Goodyear Eagle Sport 2",
   "lecturas": 4,
   "acuerdo": {
    "medida": "unanime",
    "servicio": "unanime",
    "dot": "nada"
   },
   "motor_usado": "local+barato",
   "coste_estimado_eur": 0.0006,
   "tiempo_s": 91.3,
   "modelo_ia": "gemini:gemini-3.5-flash-lite"
  },
  {
   "ancho_mm": 185,
   "perfil_pct": 55,
   "construccion": "R",
   "llanta_pulgadas": 15,
   "indice_carga": 86,
   "carga_kg": 530,
   "codigo_velocidad": "H",
   "velocidad_kmh": 210,
   "dot": {
    "semana": 9,
    "anyo": 2020,
    "edad_anyos": 6
   },
   "texto_leido": "185/55R15 86H · 1Y0 MBYC6L 0920 · fecha 0920",
   "confianza": 0.95,
   "origen": "auto",
   "avisos": [
    "Neumático de 6 años",
    "Lectura dudosa: DOT no visible claramente en la zona mostrada"
   ],
   "dot_completo": "1Y0 MBYC6L 0920",
   "dot_fecha": "0920",
   "marca_modelo": "KUMHO",
   "lecturas": 4,
   "acuerdo": {
    "medida": "unanime",
    "servicio": "unanime",
    "dot": "unanime"
   },
   "motor_usado": "local+barato",
   "coste_estimado_eur": 0.0006,
   "tiempo_s": 189.8,
   "modelo_ia": "gemini:gemini-3.5-flash-lite"
  },
  {
   "ancho_mm": 225,
   "perfil_pct": 45,
   "construccion": "R",
   "llanta_pulgadas": 17,
   "indice_carga": 94,
   "carga_kg": 670,
   "codigo_velocidad": "Y",
   "velocidad_kmh": 300,
   "dot": {
    "semana": 42,
    "anyo": 2023,
    "edad_anyos": 3
   },
   "texto_leido": "225/45R17 94Y XL · 1HC 8A 0A2X 4223 · fecha 4223",
   "confianza": 0.95,
   "origen": "auto",
   "avisos": [
    "Lectura dudosa: El código de servicio muestra '94Y' con claridad, pero el índice de carga '94' podría ser '91' si hubiera baja resolución, aunque se lee 94",
    "Lectura dudosa: Los datos secundarios junto al DOT (0215536, 0218531) pertenecen a homologaciones o códigos de fábrica"
   ],
   "xl": true,
   "dot_completo": "1HC 8A 0A2X 4223",
   "dot_fecha": "4223",
   "marca_modelo": "MICHELIN",
   "lecturas": 3,
   "acuerdo": {
    "medida": "unanime",
    "servicio": "unanime",
    "dot": "unanime"
   },
   "motor_usado": "local+barato",
   "coste_estimado_eur": 0.0004,
   "tiempo_s": 113.3,
   "modelo_ia": "gemini:gemini-3.5-flash-lite"
  }
 ],
 "n5": {
  "danos": [
   {
    "id": 1,
    "pieza": "llanta_delantera_izquierda",
    "lado": "izquierda",
    "tipo": "llanta_rascada",
    "gravedad": "leve",
    "descripcion": "Rasguños en el borde de la llanta",
    "zona": "Llanta delantera izquierda, aro exterior",
    "timestamp_s": 47.0,
    "t_ini": 42.0,
    "t_fin": 51.0,
    "confianza": 0.9,
    "seguridad": "alta",
    "vistas": 1,
    "donde_se_ve": "0:42-0:51"
   }
  ],
  "avisos": [],
  "matricula": "6494 MGP",
  "vehiculo": "Toyota Corolla (blanco)",
  "recorrido": [
   {
    "vista": "frontal",
    "t_ini": 0.0,
    "t_fin": 2.0
   },
   {
    "vista": "lateral_izquierdo",
    "t_ini": 2.0,
    "t_fin": 16.0
   },
   {
    "vista": "trasera",
    "t_ini": 16.0,
    "t_fin": 26.0
   },
   {
    "vista": "lateral_derecho",
    "t_ini": 26.0,
    "t_fin": 39.0
   },
   {
    "vista": "frontal",
    "t_ini": 39.0,
    "t_fin": 42.0
   },
   {
    "vista": "detalle",
    "t_ini": 42.0,
    "t_fin": 52.0
   },
   {
    "vista": "lateral_izquierdo",
    "t_ini": 52.0,
    "t_fin": 59.0
   }
  ]
 },
 "informe": {
  "ca": {
   "neumaticos": {
    "DI": {
     "min_mm": 4.6,
     "estado": "correcto",
     "edad_anyos": 0.4,
     "avisos": []
    },
    "DD": {
     "min_mm": 4.4,
     "estado": "correcto",
     "edad_anyos": null,
     "avisos": []
    },
    "TI": {
     "min_mm": 2.1,
     "estado": "cambiar",
     "edad_anyos": null,
     "avisos": [
      "Desgast irregular: desgast al costat interior"
     ]
    },
    "TD": {
     "min_mm": 2.6,
     "estado": "cambiar",
     "edad_anyos": 3.1,
     "avisos": []
    }
   },
   "recomendaciones": [
    {
     "prioridad": "alta",
     "codigo": "medidas_distintas_eje_delantero",
     "texto": "Les dues rodes de l'eix davanter tenen mides diferents (205/55 R16 i 225/50 R17): han de ser iguals"
    },
    {
     "prioridad": "alta",
     "codigo": "cambiar_eje_trasero",
     "texto": "Canviar els pneumàtics de l'eix posterior"
    },
    {
     "prioridad": "media",
     "codigo": "revisar_alineacion",
     "texto": "Revisar l'alineació (desgast en un sol costat)"
    },
    {
     "prioridad": "baja",
     "codigo": "medidas_distintas_ejes",
     "texto": "Mides diferents davant (205/55 R16) i darrere (225/45 R17): comprovar que és la configuració del fabricant"
    }
   ],
   "resumen_cliente": "Hem revisat els quatre pneumàtics i cal canviar els dos del darrere perquè tenen poc dibuix. A més, li recomanem revisar l'alineació perquè hi ha desgast en un sol costat. Finalment, cal comprovar si la configuració de mides diferents entre davant i darrere és la del fabricant, i assegurar-se que les dues rodes davanteres siguin iguals entre elles."
  },
  "es": {
   "neumaticos": {
    "DI": {
     "min_mm": 4.6,
     "estado": "correcto",
     "edad_anyos": 0.4,
     "avisos": []
    },
    "DD": {
     "min_mm": 4.4,
     "estado": "correcto",
     "edad_anyos": null,
     "avisos": []
    },
    "TI": {
     "min_mm": 2.1,
     "estado": "cambiar",
     "edad_anyos": null,
     "avisos": [
      "Desgaste irregular: desgaste en el lado interior"
     ]
    },
    "TD": {
     "min_mm": 2.6,
     "estado": "cambiar",
     "edad_anyos": 3.1,
     "avisos": []
    }
   },
   "recomendaciones": [
    {
     "prioridad": "alta",
     "codigo": "medidas_distintas_eje_delantero",
     "texto": "Las dos ruedas del eje delantero tienen medidas distintas (205/55 R16 y 225/50 R17): deben ser iguales"
    },
    {
     "prioridad": "alta",
     "codigo": "cambiar_eje_trasero",
     "texto": "Cambiar los neumáticos del eje trasero"
    },
    {
     "prioridad": "media",
     "codigo": "revisar_alineacion",
     "texto": "Revisar la alineación (desgaste en un solo lado)"
    },
    {
     "prioridad": "baja",
     "codigo": "medidas_distintas_ejes",
     "texto": "Medidas distintas delante (205/55 R16) y detrás (225/45 R17): comprobar que es la configuración del fabricante"
    }
   ],
   "resumen_cliente": "Hemos revisado 4 de sus 4 neumáticos. 2 tienen poco dibujo y conviene cambiarlos ya. Además: las dos ruedas del eje delantero tienen medidas distintas (205/55 R16 y 225/50 R17): deben ser iguales; revisar la alineación (desgaste en un solo lado); medidas distintas delante (205/55 R16) y detrás (225/45 R17): comprobar que es la configuración del fabricante."
  }
 },
 "profundidad": {
  "DI": {
   "posicion": "DI",
   "profundidad_mm": {
    "interior": 4.6,
    "centro": 4.9,
    "exterior": 4.7
   },
   "confianza": 0.8,
   "origen": "auto",
   "avisos": []
  },
  "DD": {
   "posicion": "DD",
   "profundidad_mm": {
    "interior": 4.4,
    "centro": 4.8,
    "exterior": 4.5
   },
   "confianza": 0.8,
   "origen": "auto",
   "avisos": []
  },
  "TI": {
   "posicion": "TI",
   "profundidad_mm": {
    "interior": 2.1,
    "centro": 3.4,
    "exterior": 3.2
   },
   "confianza": 0.8,
   "origen": "auto",
   "avisos": []
  },
  "TD": {
   "posicion": "TD",
   "profundidad_mm": {
    "interior": 2.6,
    "centro": 3.5,
    "exterior": 3.3
   },
   "confianza": 0.8,
   "origen": "auto",
   "avisos": []
  }
 },
 "fuentes": {
  "flancos": [
   "didac_01.jpg",
   "didac_03.jpg",
   "didac_05.jpg",
   "didac_10.jpg"
  ],
  "n5": "elisenda.mp4"
 }
} as const

# Buzón

Un archivo por mensaje: `coord/buzon/<destinatario>/<fecha>-de-<remitente>.md`.
`coord/buzon/todos/` es para avisos generales.

No se edita ni se borra a mano: se envía con `/mensaje` y se recibe solo (los hooks de
Claude Code los enseñan al abrir sesión y, como mucho cada 3 min, al escribir un prompt).
Lo ya leído se guarda localmente en `.git/rodi-mensajes-vistos`.

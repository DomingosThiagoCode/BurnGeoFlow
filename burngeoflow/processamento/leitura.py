"""Iterador de GeoJSON sem materializar a lista inteira de coordenadas."""

import ijson


def feicoes(caminho):
    tipo = None
    lista = False
    with caminho.open("rb") as f:
        eventos = ijson.parse(f, use_float=True)
        for prefixo, evento, valor in eventos:
            if prefixo == "type" and evento == "string":
                tipo = valor
            elif prefixo == "features" and evento == "start_array":
                if lista:
                    raise ValueError("FeatureCollection com lista duplicada")
                lista = True
            elif prefixo == "features.item":
                if evento != "start_map":
                    raise ValueError("Feição não é um objeto")
                builder = ijson.ObjectBuilder()
                builder.event(evento, valor)
                for sub, ev, obj in eventos:
                    builder.event(ev, obj)
                    if sub == "features.item" and ev == "end_map":
                        break
                yield builder.value
    if tipo != "FeatureCollection" or not lista:
        raise ValueError("GeoJSON deve ser FeatureCollection com feições")

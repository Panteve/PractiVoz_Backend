import calendar


def sumar_meses(fecha, meses):
    """Suma meses a una fecha. Si el día no existe en el mes destino, usa el último día.

    Ej.: 31 de diciembre + 2 meses = 28 (o 29) de febrero.
    """
    mes_total = fecha.month - 1 + meses
    anio = fecha.year + mes_total // 12
    mes = mes_total % 12 + 1
    dia = min(fecha.day, calendar.monthrange(anio, mes)[1])
    return fecha.replace(year=anio, month=mes, day=dia)

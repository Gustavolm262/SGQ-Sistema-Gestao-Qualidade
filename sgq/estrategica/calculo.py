"""Gestão Estratégica › cálculo: resultado de cada indicador em cada mês, média anual, estado (cumpre / não cumpre) e tendência.

Funções puras (não tocam na base de dados): recebem os dados já lidos.

· Cada indicador tem uma «fórmula» (JSON) que diz como sai dos dados de base. Tipos:
    r  razão   [«r», dado A, dado B, multiplicador]       A / B × multiplicador   (ex.: orçamentos adjudicados / apresentados × 100)
    m  rentabilidade [«m»]                                  (orçado − custo) / orçado × 100
    a  média   [«a», dado]                                  valor médio do dado no período (ex.: satisfação dos clientes)
    s  soma    [«s», dado]                                  soma do dado no período (ex.: reclamações)
    v  vendas  [«v»]                                        crescimento do volume de negócios face ao ano anterior (em %)
    c  carteira [«c»]                                       carteira de encomendas em meses de faturação
    h  formação [«h»]                                       horas de formação interna por colaborador, no ano
  Sem fórmula, o resultado é escrito à mão (e o histórico trazido do programa anterior também está guardado assim).
· «monit» diz em que meses o indicador tem resultado: M todos os meses, T no fim de cada trimestre, S no fim de cada semestre, A só em dezembro.
· O resultado anual é a média dos meses que têm valor. O estado compara-o com a meta, no sentido do indicador (> maior é melhor, < menor é melhor)."""

MESES = ("Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez")
ESTADOS = {"c": "Cumpre", "n": "Não cumpre", "s": "Sem dados", "d": "A definir"}
SENTIDOS = {"": "sem meta", ">": "maior que", ">=": "maior ou igual a", "<": "menor que", "<=": "menor ou igual a"}
MONIT = {"M": "Mensal", "T": "Trimestral", "S": "Semestral", "A": "Anual"}


def intervalo(monit, k):
    """Meses (de, até) que entram no resultado do mês k (0 = janeiro) deste indicador, ou None se o indicador não tem resultado nesse mês."""
    if monit == "M":
        return k, k
    if monit == "T" and k % 3 == 2:
        return k - 2, k
    if monit == "S" and k % 6 == 5:
        return k - 5, k
    if monit == "A" and k == 11:
        return 0, 11
    return None


def _av(aux, tipos, ano, chave, a, b):
    """(valor, n) do dado «chave» entre os meses a e b: a soma (a média, se o dado é do tipo «a») e quantos meses estavam preenchidos."""
    meses = aux.get(ano, {}).get(chave, {})
    vs = [meses[k] for k in range(a, b + 1) if meses.get(k) is not None]
    if not vs:
        return 0.0, 0
    t = sum(vs)
    return (t / len(vs) if tipos.get(chave) == "a" else t), len(vs)


def calcular_mes(ind, ano, k, aux, tipos, ref_vn):
    """Resultado calculado do indicador no mês k a partir dos dados de base, ou None (sem fórmula, mês sem resultado ou dados em falta)."""
    f = ind.get("formula")
    if not f or not aux.get(ano):
        return None
    j = intervalo(ind.get("monit") or "M", k)
    if not j:
        return None
    a, b = j
    ref = ref_vn / 12.0 if ref_vn else 0
    t = f[0]
    if t == "r":
        x, cx = _av(aux, tipos, ano, f[1], a, b)
        d, _ = _av(aux, tipos, ano, f[2], a, b)
        return x / d * f[3] if cx and d else None
    if t == "m":
        o, co = _av(aux, tipos, ano, "orc", a, b)
        u, _ = _av(aux, tipos, ano, "custo", a, b)
        return (o - u) / o * 100 if co and o else None
    if t in ("a", "s"):
        v, n = _av(aux, tipos, ano, f[1], a, b)
        return v if n else None
    if t == "v":
        v, n = _av(aux, tipos, ano, "vn", 0, k)
        return (v / (k + 1) / ref - 1) * 100 if n and ref else None
    if t == "c":
        v, n = _av(aux, tipos, ano, "cart", a, b)
        return v / ref if n and ref else None
    if t == "h":
        v, n = _av(aux, tipos, ano, "hf_int", 0, 11)
        w, nw = _av(aux, tipos, ano, "colab", 0, 11)
        return v / w if n and nw and w else None
    return None


def referencia_vn(aux, ano, config):
    """Volume de negócios do ano anterior (referência dos indicadores 1 e 4): o valor indicado em Dados de base e, se não houver, a soma dos meses do ano anterior."""
    v = config.get(ano)
    if v:
        return v
    meses = aux.get(ano - 1, {}).get("vn", {})
    return sum(meses.values()) if meses else 0


def media(valores):
    vs = [v for v in valores if v is not None]
    return sum(vs) / len(vs) if vs else None


def estado(ind, anual):
    """c cumpre · n não cumpre · s sem dados · d a definir (sem meta ou sem sentido)."""
    m, s = ind.get("meta"), ind.get("sentido") or ""
    if m is None or not s:
        return "d"
    if anual is None:
        return "s"
    ok = {"<": anual < m, "<=": anual <= m, ">": anual > m, ">=": anual >= m}[s]
    return "c" if ok else "n"


def serie_indicador(ind, anos, aux, tipos, manual, refs):
    """{ano: {v: [12 valores ou None], c: [12 × 0/1 (1 = calculado dos dados de base)], a: média anual, e: estado}} para todos os anos."""
    out = {}
    for ano in anos:
        v, c = [], []
        for k in range(12):
            calc = calcular_mes(ind, ano, k, aux, tipos, refs.get(ano, 0))
            if calc is not None:
                v.append(calc)
                c.append(1)
            else:
                # só os meses em que o indicador se mede entram na média. Um valor antigo num mês que não é devido (ex.: janeiro num trimestral)
                # não conta; só vale, no mês devido do seu período, quando esse mês está vazio (ex.: o resultado anual guardado em junho passa a valer em dezembro)
                monit = ind.get("monit") or "M"
                iv = intervalo(monit, k)
                x = manual.get((ind["id"], ano, k)) if iv else None
                if iv and x is None:
                    x = next((manual.get((ind["id"], ano, j)) for j in range(iv[1], iv[0] - 1, -1)
                              if intervalo(monit, j) is None and manual.get((ind["id"], ano, j)) is not None), None)
                v.append(x)
                c.append(0)
        a = media(v)
        e = estado(ind, a)
        t = tendencia_mensal(ind, v)
        out[ano] = {"v": v, "c": c, "a": a, "e": e, "t": t, "sm": semaforo(e, t)}
    return out


def tendencia_mensal(ind, valores):
    """Tendência dos últimos resultados do ano: compara a média dos 3 mais recentes com a dos 3 anteriores (com poucos resultados, a segunda metade com a primeira).
    «melhora», «piora», «igual» ou '' (sem sentido da meta ou com menos de 2 resultados)."""
    s = (ind.get("sentido") or "")[:1]
    v = [x for x in valores if x is not None]
    if len(v) < 2 or not s:
        return ""
    if len(v) >= 6:
        rec, ant = v[-3:], v[-6:-3]
    else:
        m = len(v) // 2
        rec, ant = v[m:], v[:m]
    d = sum(rec) / len(rec) - sum(ant) / len(ant)
    if abs(d) < 1e-9:
        return "igual"
    return "melhora" if (d > 0) == (s == ">") else "piora"


def semaforo(estado_, tend):
    """v verde (cumpre e não piora) · a amarelo (cumpre mas piora: a vigiar; ou não cumpre mas melhora: a recuperar) · r vermelho (não cumpre e não melhora) · '' sem meta ou sem dados."""
    if estado_ == "c":
        return "a" if tend == "piora" else "v"
    if estado_ == "n":
        return "a" if tend == "melhora" else "r"
    return ""


def tendencia(ind, serie, anos):
    """Compara os dois últimos anos com resultado: «melhora», «piora», «igual» ou '' (sem meta, sem sentido ou sem dois anos com dados)."""
    s = (ind.get("sentido") or "")[:1]
    com = [serie[a]["a"] for a in anos if serie[a]["a"] is not None]
    if len(com) < 2 or not s:
        return ""
    d = com[-1] - com[-2]
    if abs(d) < 1e-12:
        return "igual"
    return "melhora" if (d > 0) == (s == ">") else "piora"


def eficacia(estados):
    """Percentagem de indicadores que cumprem entre os que têm meta e dados (None se nenhum)."""
    c, n = estados.count("c"), estados.count("n")
    return round(100.0 * c / (c + n)) if c + n else None


# ---------------------------------------------------------------- riscos e oportunidades
def nivel(prob, sev):
    return (prob or 0) * (sev or 0)


def classe_nivel(oportunidade, v):
    """Classificação do nível (probabilidade × severidade). Risco: Prioritário ≥ 20, Não aceite ≥ 15, Aceite (monitorizar) ≥ 8, Aceite. Oportunidade: Estratégica, Significativa, Moderada, Menor."""
    if oportunidade:
        return "Estratégica" if v >= 20 else "Significativa" if v >= 15 else "Moderada" if v >= 8 else "Menor"
    return "Prioritário" if v >= 20 else "Não aceite" if v >= 15 else "Aceite (monitorizar)" if v >= 8 else "Aceite"


def suspeito(valor, outros, meta):
    """Texto a explicar porque um valor lançado parece fora do normal, ou '' se parece normal.
    «outros» = os restantes resultados do indicador (já lançados, ano em causa e, se poucos, o anterior); «meta» = a meta (ou None).
    Regras: com 3 ou mais resultados, 10 vezes acima ou abaixo da mediana deles; com menos, 10 vezes acima da meta."""
    if valor is None:
        return ""
    vs = sorted(x for x in outros if x is not None)
    if len(vs) >= 3:
        m = vs[len(vs) // 2] if len(vs) % 2 else (vs[len(vs) // 2 - 1] + vs[len(vs) // 2]) / 2
        if m and abs(valor) >= 10 * abs(m):
            return "é pelo menos 10 vezes maior do que os outros resultados (normalmente à volta de %s)" % ("%g" % round(m, 2)).replace(".", ",")
        if m and valor != 0 and abs(valor) <= abs(m) / 10:
            return "é pelo menos 10 vezes menor do que os outros resultados (normalmente à volta de %s)" % ("%g" % round(m, 2)).replace(".", ",")
        return ""
    if meta and abs(valor) >= 10 * abs(meta):
        return "é pelo menos 10 vezes maior do que a meta (%s)" % ("%g" % round(meta, 2)).replace(".", ",")
    return ""

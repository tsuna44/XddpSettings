def check_batch(values, mode):
    results = []
    for v in values:
        if v is None:
            if mode == "strict":
                return None
            continue
        if mode == "strict":
            if v < 0 or v > 100:
                results.append(("ng", v))
            else:
                results.append(("ok", v))
        else:
            if v < 0:
                results.append(("low", v))
            elif v > 100:
                results.append(("high", v))
            else:
                results.append(("ok", v))
    return results

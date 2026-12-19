from collections import defaultdict
from heapq import nsmallest

from ortools.constraint_solver import pywrapcp
from ortools.constraint_solver import routing_enums_pb2 as enums
from ortools.sat.python import cp_model

from .weights import compatible, km


def assign(rs, ss, free, confidence, minutes, scores, vans):
    model = cp_model.CpModel()
    loads = defaultdict(list)
    objective = []
    options = []
    for r in rs:
        if not any(v.capacity >= r.fields.count for v in vans):
            continue
        candidates = (
            s for s in ss if free.get(s.code, 0) >= r.fields.count and compatible(r, s)
        )
        flags = []
        for s in nsmallest(8, candidates, key=lambda s: km(r, s)):
            flag = model.new_bool_var("")
            options.append((r, s, flag))
            flags.append(flag)
            loads[s.code].append(r.fields.count * flag)
            cost = (
                minutes(r, s)
                + {"unknown": 25, "stale": 10, "reported": 0}[confidence[s.code]]
            )
            objective.append((round(10000 * scores[r.rid]) - cost) * flag)
        if flags:
            model.add_at_most_one(flags)
    for code, terms in loads.items():
        model.add(sum(terms) <= free[code])
    model.maximize(sum(objective))
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.max_time_in_seconds = 0.8
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError("No bed assignment within budget")
    return {r.rid: s for r, s, f in options if solver.value(f)}


def route(vans, rs, assigned, minutes, horizon, scores, commit, fast):
    """Open routes to a shared zero-cost sink. Time includes two minutes of handling per stop."""
    n = len(vans)
    nodes = [*vans]
    demands = [0] * n
    for r in rs:
        nodes.extend([r, assigned[r.rid]])
        demands.extend([r.fields.count, -r.fields.count])
    end = len(nodes)
    manager = pywrapcp.RoutingIndexManager(end + 1, n, list(range(n)), [end] * n)
    model = pywrapcp.RoutingModel(manager)
    matrix = [
        [0 if i == j else minutes(a, b) + 2 for j, b in enumerate(nodes)] + [0]
        for i, a in enumerate(nodes)
    ]
    matrix.append([0] * (end + 1))
    transit = model.RegisterTransitMatrix(matrix)
    model.AddDimension(transit, 0, horizon, True, "time")
    time = model.GetDimensionOrDie("time")
    # Changing a crew's next pickup must save at least 15 objective minutes.
    costs = [row.copy() for row in matrix]
    for i, v in enumerate(vans):
        if v.vanId in commit:
            for j in range(n, end):
                if j % 2 != n % 2 or nodes[j].rid != commit[v.vanId]:
                    costs[i][j] += 15
            costs[i][end] += 15
    model.SetArcCostEvaluatorOfAllVehicles(model.RegisterTransitMatrix(costs))
    model.AddDimensionWithVehicleCapacity(
        model.RegisterUnaryTransitVector(demands + [0]),
        0,
        [v.capacity for v in vans],
        True,
        "load",
    )
    for k, r in enumerate(rs):
        a, b = map(manager.NodeToIndex, (n + 2 * k, n + 2 * k + 1))
        model.AddPickupAndDelivery(a, b)
        solver = model.solver()
        solver.Add(model.VehicleVar(a) == model.VehicleVar(b))
        solver.Add(time.CumulVar(a) <= time.CumulVar(b))
        model.AddDisjunction([a], round(10000 * scores[r.rid]))
        model.AddDisjunction([b], 0)
    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = enums.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = (
        enums.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    params.time_limit.FromMilliseconds(350 if fast else 5000)
    params.solution_limit = 10 if fast else 100
    result = model.SolveWithParameters(params)
    if not result:
        return None
    out = []
    for i, v in enumerate(vans):
        idx = model.Start(i)
        while True:
            idx = result.Value(model.NextVar(idx))
            if model.IsEnd(idx):
                break
            index = manager.IndexToNode(idx) - n
            out.append((v, rs[index // 2], "drop" if index % 2 else "pickup"))
    return out

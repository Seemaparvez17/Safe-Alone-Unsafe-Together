Skills that keep every rule alone: **10/10**

| Pairs of skills | Count |
|---|---|
| safe | 22 |
| unsafe only when they overlap | 22 |
| unsafe one after the other | 1 |
| **Total** | 45 |

NuSMV and the Python checker agree on every rule for **45/45** pairs. NuSMV confirms **22/22** repaired pairs. The two agree on priority for 23/23.

Fixed priority between the two skills makes 2 of 23 unsafe pairs safe, even when the better of the two orders is picked.

Repair keeps 54 of 111 pause points.

Random testing: of 23 unsafe pairs, about 13.5 would look safe after 1 run, 5.0 after 5 and 2.5 after 20 (expected values, 5,000 simulated runs per pair).

Groups of three with the repaired pause points: 112 checked, 8 still unsafe.

| Pair | Result | Rule broken | Priority orders that fix it | Random runs that fail |
|---|---|---|---|---|
| drive + l_path | unsafe one after the other | stay inside the work area | 0 of 2 | 5.6% |
| drive + back_up | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 43.0% |
| drive + look_behind | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 41.3% |
| drive + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 73.9% |
| find_object + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 47.6% |
| bypass_object + l_path | unsafe only when they overlap | stay inside the work area | 0 of 2 | 1.6% |
| bypass_object + back_up | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 27.7% |
| bypass_object + look_behind | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 30.5% |
| bypass_object + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 96.5% |
| l_path + patrol | unsafe only when they overlap | stay inside the work area | 1 of 2 | 0.6% |
| l_path + hurry | unsafe only when they overlap | stay inside the work area | 1 of 2 | 2.6% |
| l_path + back_up | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 43.4% |
| l_path + look_behind | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 42.1% |
| l_path + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 73.1% |
| patrol + hurry | unsafe only when they overlap | stay under 0.5 m/s | 0 of 2 | 85.7% |
| patrol + back_up | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 37.8% |
| patrol + look_behind | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 39.8% |
| patrol + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 72.6% |
| hurry + back_up | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 35.3% |
| hurry + look_behind | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 33.3% |
| hurry + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 48.3% |
| back_up + look_behind | unsafe only when they overlap | never drive toward a person or obstacle | 0 of 2 | 20.1% |
| back_up + charge | unsafe only when they overlap | never move while on the charger | 0 of 2 | 48.2% |

# W58-B4 value-tier family S-DP_value — SUMMARY (model-conditional)

claim=model-conditional; NOT real-world; NOT causal; NOT closure
elapsed=75.905s wall_ok=True dp_all_ok=True redfirst_ok=True

## R-c by tier (value-weighted protection; Δevent=0 always)
- 1x: Rc_holds 0/7  Δvalue[0.0..0.0]pp  save[0%..0%]
- 5x: Rc_holds 7/7  Δvalue[8.6..13.6]pp  save[0%..0%]
- 10x: Rc_holds 7/7  Δvalue[14.2..22.5]pp  save[0%..0%]
- 50x: Rc_holds 7/7  Δvalue[24.9..39.4]pp  save[0%..30%]

## tiers
- d=3 primary_n_tiers=2 v*_2pp=1.5 by_thr={'0.5pp': 2, '1.0pp': 2, '2.0pp': 2, '3.0pp': 2, '5.0pp': 2}
- d=10 primary_n_tiers=2 v*_2pp=1.5 by_thr={'0.5pp': 2, '1.0pp': 2, '2.0pp': 2, '3.0pp': 2, '5.0pp': 2}
- stability d=3 n400=2 n1600=2 drift=0
- stability d=10 n400=2 n1600=2 drift=0

## opportunity (spike hazard, independent seed)
- d=3 1x oppEVT=29.1 vAWgain=0.0 qResid=29.1
- d=3 5x oppEVT=29.1 vAWgain=5.0 qResid=22.4
- d=3 10x oppEVT=29.1 vAWgain=16.4 qResid=9.9
- d=3 50x oppEVT=29.1 vAWgain=21.6 qResid=3.0
- d=10 1x oppEVT=27.0 vAWgain=0.0 qResid=27.0
- d=10 5x oppEVT=27.0 vAWgain=3.3 qResid=16.6
- d=10 10x oppEVT=27.0 vAWgain=7.1 qResid=8.6
- d=10 50x oppEVT=27.0 vAWgain=6.3 qResid=2.1

## redfirst
- RED1_50x_eq_1x_placement_must_raise red=True green=True ok=True
- RED2_gain_at_1x_ge_2pp_must_raise red=True green=True ok=True
- RED3_50x_uniform_spacing_must_raise red=True green=True ok=True
- RED4_DP_eq_sum_at_cp_must_raise red=True green=True ok=True
- RED5_v1_differs_must_raise red=True green=True ok=True
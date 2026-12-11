# Task 1.3 match check: results (agent_precheck)

Rules `open-v0.1` match_check: n=100, seed 20261211, pass at 95%.

- Answered: 100 of 100
- Correct road and direction: **90 of 100 (90%)**; 'can't tell' counts as not matched
- **G1 match check: FAIL**

## By stratum

```
verdict  correct  wrong_road  wrong_direction  cannot_tell  share_correct
stratum                                                                  
hard          42           0                0            8           0.84
random        48           1                0            1           0.96
```

## By zone

```
verdict      correct  wrong_road  wrong_direction  cannot_tell  share_correct
zone                                                                         
D1                57           0                0            1          0.983
D2                14           0                0            3          0.824
D3-Gurugram       19           1                0            5          0.760
```

## By camera (360 = True)

```
verdict  correct  wrong_road  wrong_direction  cannot_tell  share_correct
is_pano                                                                  
False         52           1                0            6          0.881
True          38           0                0            3          0.927
```

## Not correct

| check | stratum | zone | verdict | road | other road | to link end | note |
|---|---|---|---|---|---|---|---|
| M023 | random | D1 | cannot_tell | primary Jangpura Road Flyover | 2.7 m | 144.3 m | 'Jangpura Road Flyover' way; median kerb on the left and a bus beyond a railing on the right: on the deck or the road beside it? |
| M042 | random | D3-Gurugram | wrong_road | secondary Old Delhi Gurgaon Road Flyover | 9.5 m | 217.0 m | assigned to 'Old Delhi Gurgaon Road Flyover' but the camera is at ground level beside the ramp wall |
| M053 | hard | D2 | cannot_tell | primary_link  | 0.6 m | 0.3 m | phone through side window at a median gap; short primary_link |
| M064 | hard | D2 | cannot_tell | tertiary  | 0.9 m | 0.5 m | unnamed one-way at a wide junction, link end 0.5 m |
| M065 | hard | D3-Gurugram | cannot_tell | secondary  | 11.8 m | 7.2 m | camera is on an elevated deck (parapets both sides); unnamed way among 5 parallel ways |
| M079 | hard | D3-Gurugram | cannot_tell | secondary_link Sector Road to Sector 56 | 5.5 m | 3.4 m | slip road under a flyover; several parallel ways |
| M082 | hard | D2 | cannot_tell | primary Moolchand Underpass | 1.9 m | 31.8 m | 'Moolchand Underpass' way but the view shows an at-grade road; camera 3 m off the line |
| M083 | hard | D3-Gurugram | cannot_tell | secondary_link  | 4.2 m | 3.9 m | slip road under the metro viaduct; view follows the main road |
| M091 | hard | D3-Gurugram | cannot_tell | secondary_link  | 1.6 m | 36.4 m | U-turn slip under a flyover |
| M098 | hard | D3-Gurugram | cannot_tell | tertiary_link  | 7.0 m | 9.4 m | slip road beside the main road under the metro; camera between ways |

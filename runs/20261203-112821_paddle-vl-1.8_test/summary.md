# Run 20261203-112821_paddle-vl-1.8_test

## By all

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 96 | 84.4% | 97.9% | 65.6% | 60.4% | 84.4% | 28.1% | 84.4% | 32.0% | 15.6% | 34 | 11.44 |

## By lang

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ar | 48 | 75.0% | 97.9% | 43.8% | 35.4% | 75.0% | 25.0% | 75.0% | 32.5% | 27.8% | 27 | 7.45 |
| fr | 48 | 93.8% | 97.9% | 87.5% | 85.4% | 93.8% | 31.2% | 93.8% | 30.0% | 3.5% | 7 | 15.43 |

## By condition

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clean | 32 | 87.5% | 100.0% | 78.1% | 71.9% | 87.5% | 37.5% | 87.5% | 27.3% | 7.3% | 8 | 12.46 |
| photo | 32 | 81.2% | 100.0% | 62.5% | 56.2% | 81.2% | 21.9% | 81.2% | 33.3% | 18.8% | 12 | 9.06 |
| scan | 32 | 84.4% | 93.8% | 56.2% | 53.1% | 84.4% | 25.0% | 84.4% | 33.3% | 20.8% | 14 | 12.81 |

## By layout

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| form | 45 | 86.7% | 97.8% | 66.7% | 62.2% | 86.7% | 0.0% | 86.7% | 18.2% | 5.2% | 18 | 12.71 |
| letterhead | 27 | 77.8% | 96.3% | 66.7% | 55.6% | 77.8% | 66.7% | 77.8% | 62.5% | 24.7% | 6 | 10.88 |
| modern | 24 | 87.5% | 100.0% | 62.5% | 62.5% | 87.5% | 37.5% | 87.5% | 16.7% | 25.0% | 10 | 9.70 |

## By decor.stamp_overlaps_text

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| False | 72 | 83.3% | 97.2% | 65.3% | 59.7% | 83.3% | 29.2% | 83.3% | 38.5% | 19.0% | 24 | 11.16 |
| True | 24 | 87.5% | 100.0% | 66.7% | 62.5% | 87.5% | 25.0% | 87.5% | 9.1% | 5.6% | 10 | 12.29 |

## By decor.watermark

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| False | 54 | 87.0% | 100.0% | 64.8% | 57.4% | 87.0% | 31.5% | 87.0% | 26.9% | 15.4% | 19 | 10.90 |
| True | 42 | 81.0% | 95.2% | 66.7% | 64.3% | 81.0% | 23.8% | 81.0% | 37.5% | 15.9% | 15 | 12.14 |

## By decor.pattern

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| False | 63 | 88.9% | 98.4% | 71.4% | 68.2% | 88.9% | 36.5% | 88.9% | 26.9% | 12.7% | 19 | 10.06 |
| True | 33 | 75.8% | 97.0% | 54.5% | 45.5% | 75.8% | 12.1% | 75.8% | 37.5% | 21.2% | 15 | 14.09 |

## By matricule_ltr_isolated

| group | images | company_name | matricule_fiscal | address | all_three_correct | company_name_strict | address_strict | company_name_with_forms | caught | review_load | silent_errors | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| False | 15 | 80.0% | 100.0% | 26.7% | 26.7% | 80.0% | 6.7% | 80.0% | 42.9% | 33.3% | 8 | 5.83 |
| None | 48 | 93.8% | 97.9% | 87.5% | 85.4% | 93.8% | 31.2% | 93.8% | 30.0% | 3.5% | 7 | 15.43 |
| True | 33 | 72.7% | 97.0% | 51.5% | 39.4% | 72.7% | 33.3% | 72.7% | 26.9% | 25.2% | 19 | 8.19 |

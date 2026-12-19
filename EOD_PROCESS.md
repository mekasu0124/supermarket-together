# End of Day - Report -- Process Steps

Five screens in the app: `/eod` → `/eod/board` → `/eod/order` → `/eod/after` → `/eod/report` (confirm closes the day).

## Screen 1 - Replenishment  (`/eod`)

1. Pull all available inventory from the stock room and refill the shelves to 100% capacity

2. Pick the weekday shown in the game HUD (Mon..Sun; pre-filled as the day after the last closed day)

3. log new inventory count before truck order

|item|floor|storage|overflow|
|:-:|:-:|:-:|:-:|
|Pasta Penne|30|2|0|
|Water Bottle|72|0|0|
|Honey Cereals|37|0|0|
|Rice|48|10|0|
|Salt|203|19|0|
|Sugar|65|20|0|

## Screen 2 - Board Complaints  (`/eod/board`)

The manager's board has two columns that can overflow:
`found too expensive the previous day` and `not found the previous day`.
Enter, per item, how many customers complained of each.

- **not found** = the item sold out
- **too expensive** = the price was too high

## Screen 3 - Truck Order  (`/eod/order`)

> The truck order auto generates based off of the data from Screen 1.3
> 1. 100% shelf capacity on all items
> 2. at least 1 case of each item in storage
> 3. zero overflow at the end of the day

Formula: `cases = ceil(max(0, (cap + qpc) - total) / qpc)`, where `total = floor + storage + overflow`.
After the order: `floor = min(cap, total)`, `storage` = whole cases of the remainder, `overflow` = loose remainder.

Pasta Penne = 1 case(s)
Water Bottel = 2 case(s)
Honey Cereals = 2 case(s)
Rice = 1 case(s)
Salt = 1 case(s)
Sugar = 1 case(s)

(Cases are editable on the screen — e.g. Water Bottle from 72/0/0 computes 1, was ordered as 2.)

## Screen 4 - Inventory After Truck Order  (`/eod/after`)

1. Proceed with filling shelves to 100% capacity
2. Update inventory

|item|floor|storage|overflow|
|:-:|:-:|:-:|:-:|
|Pasta Penne  |30  |30  |2   |
|Water Bottle |72  |30  |19  |
|Honey Cereals|48  |20  |9   |
|Rice         |48  |30  |10  |
|Salt         |203 |50  |19  |
|Sugar        |65  |40  |20  |

## Screen 5 - Rest of Report  (`/eod/report`)

Price check is a section at the top of this screen.
### Price check

Base price and ceiling (2× base − $0.01) only change when the game changes them
(Thursday inflation, marked with a banner). Confirm the base price the game shows
for each item; the **Suggested** column is what the pricing rule says the sell
price should be. Reprice in game with the pricing gun to match.

### Report


THIS DATA IS ONLY OBTAINABLE FROM CLICKING THE RED BUTTON IN THE MANAGERS OFFICE. THIS OFFICIALLY RESETS THE DAY. YES YOU CAN CLICK THIS BUTTON FIRST AND OBTAIN THIS DATA FIRST AND THEN DO REPLENISHMENT AT THE BEGINNING OF THE DAY -> WE'RE NOT DOING THAT!!!

|Description|Count (qty and/or dollars)|
|:-:|:-:|
|total customers|50|
|times robbed|0|
|complaints about filthiness|0|
|income|377|
|money lost because of robbers|0|
|bought products cost|-$1052.40|
|rent cost|0|
|electricity cost|0|
|employee wages|0|
|other costs|-$2100|
|Day Balance|-$2775.40|

`not found products` / `too expensive products` totals are summed from Screen 2.
Day Balance is computed: income − (robber loss + bought products + rent + electricity + wages + other costs).

## After closing — Start Day Report

Closing the day generates the **Start Day Report**, a card on the dashboard with a popup
listing the price changes for the next day (item, from → to, why).

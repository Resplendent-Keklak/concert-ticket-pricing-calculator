"""
Seat-price mathematics: the two formulas and their fee lookups.

The program prices a seat with::

    seat_price = base_price
                 * (1 + pricing_contractor_fee)
                 * (1 + interchange_fee + assessment_fee + processor_markup)
                 * (1 - discount_rate)

where ``base_price`` is the automatically calculated recommended seat
price of the given section::

    base_price = expected_concert_cost
                 * number_available_seats * section_utility
                 / total_available_utility * (1 + safety_margin)

``total_available_utility`` is the sum of every available section's seat
count times its own utility, so the fraction ``number_available_seats *
section_utility / total_available_utility`` is the section's share of the
venue; multiplying by the share and the (1 + safety_margin) factor, then
dividing back out by the seat count, yields a per-seat base price.
"""

from policies import DEFAULT_SEAT_PRICE, SAFETY_MARGIN
from world import _clean, _as_float

def expected_concert_cost(cash_flow_doc):
    """
    Sum the expected cash outflows in an Event Cash Flow document.

    Per the design doc, ``expected_concert_cost`` is the *total cash
    outflow* — the sum of every expense line's ``unit_amount *
    units_transferred``; income lines do not offset it.

    Args:
        cash_flow_doc (EventCashFlow): The event's cash-flow spreadsheet.

    Returns:
        float: Total expenses in USD.
    """
    if cash_flow_doc is None or len(cash_flow_doc) == 0:
        return 0.0
    outflow = 0.0
    for _, row in cash_flow_doc.iterrows():
        amount = _as_float(row.get("unit_amount")) * _as_float(
            row.get("units_transferred"))
        if str(row.get("expense")).strip().lower() in ("true", "1"):
            outflow += amount
    return outflow

def contractor_fee(fee_table_doc, contractor_name):
    """
    Look up a pricing contractor's decimal markup.

    Args:
        fee_table_doc (PricingContractorFeeTable): Contractor fee sheet.
        contractor_name (str): Contractor to look up ("" for none).

    Returns:
        float: The fee, or 0.0 when there is no contractor/row.
    """
    if fee_table_doc is None or not _clean(contractor_name):
        return 0.0
    for _, row in fee_table_doc.iterrows():
        if _clean(row["contractor"]).lower() == contractor_name.lower():
            return _as_float(row["fee"])
    print(f"  note: contractor '{contractor_name}' is not in the Pricing "
          "Contractor Fee Table; using a fee of 0.")
    return 0.0

def average_card_fees(card_fees_doc):
    """
    Average interchange, assessment, and markup fees across methods.

    Args:
        card_fees_doc (AcceptedCreditCardFeesSheet): Card fee sheet.

    Returns:
        tuple: ``(interchange, assessment, markup)`` averages, all 0.0 for
        an empty sheet.
    """
    if card_fees_doc is None or len(card_fees_doc) == 0:
        return 0.0, 0.0, 0.0
    total = [0.0, 0.0, 0.0]
    for _, row in card_fees_doc.iterrows():
        total[0] += _as_float(row["interchange_fee"])
        total[1] += _as_float(row["assessment_fee"])
        total[2] += _as_float(row["processor_markup"])
    n = len(card_fees_doc)
    return tuple(t / n for t in total)

def total_available_utility(venue, event):
    """
    Sum of available sections' seat counts times their utilities.

    Args:
        venue (Venue): The event's venue.
        event (Event): The event whose available sections count.

    Returns:
        float: The denominator of the section base-price formula.
    """
    available = set(event.floor_sections_available)
    total = 0.0
    for section in venue.sections.values():
        if section.name not in available:
            continue
        total += len(section.seats) * section.utility
    return total

def section_base_price(venue, section, event, cash_flow_doc,
                       safety_margin=SAFETY_MARGIN):
    """
    Calculate the recommended per-seat base price for a section.

    Args:
        venue (Venue): The event's venue.
        section (Section): The section being priced.
        event (Event): The event whose availability applies.
        cash_flow_doc (EventCashFlow): Source of the expected cost.
        safety_margin (float): Contingency factor (default 20%).

    Returns:
        float: Recommended base price per seat, or the default sentinel
        price when the inputs make calculation impossible.
    """
    cost = expected_concert_cost(cash_flow_doc)
    available = set(event.floor_sections_available)
    if section.name not in available:
        print(f"  x Section {section.name} is not available for event "
              f"'{event.name}'.")
        return DEFAULT_SEAT_PRICE
    n_seats = len(section.seats)
    denominator = total_available_utility(venue, event)
    if n_seats == 0 or denominator == 0:
        return DEFAULT_SEAT_PRICE
    share = n_seats * section.utility / denominator
    return cost * share * (1 + safety_margin) / n_seats

def seat_price(base_price, pc_fee=0.0, interchange=0.0, assessment=0.0,
               markup=0.0, discount_rate=0.0):
    """
    Apply the full seat-price formula.

    Args:
        base_price (float): Recommended (or user-chosen) base price.
        pc_fee (float): Pricing contractor fee proportion.
        interchange (float): Expected interchange fee proportion.
        assessment (float): Expected assessment fee proportion.
        markup (float): Expected processor markup proportion.
        discount_rate (float): Discount proportion off the final price.

    Returns:
        float: The resulting per-seat price, rounded to cents.
    """
    price = (float(base_price) * (1 + float(pc_fee))
             * (1 + float(interchange) + float(assessment) + float(markup))
             * (1 - float(discount_rate)))
    return round(max(price, 0.0), 2)

def stored_seat_price(seat_doc, seat):
    """
    Read the currently assigned price for one seat.

    Args:
        seat_doc (SeatSheet): The user's seat sheet.
        seat (Seat): The seat to look up.

    Returns:
        float: The stored price, or the default sentinel when unset.
    """
    if seat_doc is None or "price" not in seat_doc.columns:
        return DEFAULT_SEAT_PRICE
    for _, row in seat_doc.iterrows():
        if _clean(row["seat_id"]) == seat.seat_id:
            value = _as_float(row.get("price"), DEFAULT_SEAT_PRICE)
            return value if value > 0 else DEFAULT_SEAT_PRICE
    return DEFAULT_SEAT_PRICE

def assign_seat_price(seat_doc, seat, price):
    """
    Write a seat's price into the Seat Sheet and save it.

    Args:
        seat_doc (SeatSheet): The user's seat sheet.
        seat (Seat): The seat being priced.
        price (float): New price in USD.

    Returns:
        bool: True when the sheet was updated and saved.
    """
    if seat_doc is None:
        print("  x There is no Seat Sheet document to price against.")
        return False
    if "price" not in seat_doc.columns:
        seat_doc["price"] = DEFAULT_SEAT_PRICE
    for position, (_, row) in enumerate(seat_doc.iterrows()):
        if _clean(row["seat_id"]) == seat.seat_id:
            seat_doc.set_value(position, "price", round(float(price), 2))
            return seat_doc.save()
    print(f"  x Seat {seat.seat_id} is not on the Seat Sheet.")
    return False

def assign_section_price(seat_doc, venue, section_name, price):
    """
    Write one price to every seat of a section and save.

    Args:
        seat_doc (SeatSheet): The user's seat sheet.
        venue (Venue): Venue owning the section.
        section_name (str): Section code to price.
        price (float): New per-seat price in USD.

    Returns:
        bool: True when at least one seat was updated and saved.
    """
    if seat_doc is None:
        print("  x There is no Seat Sheet document to price against.")
        return False
    if "price" not in seat_doc.columns:
        seat_doc["price"] = DEFAULT_SEAT_PRICE
    updated = 0
    for position, (_, row) in enumerate(seat_doc.iterrows()):
        if (_clean(row["venue"]) == venue.name
                and _clean(row["section"]) == section_name):
            seat_doc.set_value(position, "price", round(float(price), 2))
            updated += 1
    if updated == 0:
        print(f"  x No seats for section {section_name} at venue "
              f"{venue.name} are on the Seat Sheet.")
        return False
    return seat_doc.save()

def contractor_counter(fee, user_offer):
    """
    Simulate one round of negotiating a contractor fee.

    The contractor never accepts below 85% of the listed fee, concedes
    half the gap on each round, and names its counter. We decided to
    forgo using normal probability for reassignment because it felt like
    we were already importing too many modules.

    Args:
        fee (float): The contractor's current asking fee.
        user_offer (float): The fee proportion the user is offering.

    Returns:
        tuple: ``(accepted, counter_fee)`` where accepted is whether the
        offer was taken and counter_fee is the contractor's next ask.
    """
    if user_offer < 0 or user_offer > 1:
        return False, fee
    floor = fee * 0.85
    if user_offer >= floor:
        return True, user_offer
    counter = (fee + max(user_offer, 0.0)) / 2
    counter = max(counter, floor)
    return False, round(counter, 5)

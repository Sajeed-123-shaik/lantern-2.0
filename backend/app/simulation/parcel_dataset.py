"""Deterministic 30-parcel delivery dataset for Lantern 2.0 (Explicitly Simulated)."""

from __future__ import annotations

from typing import List

from app.optimization.models import DeliveryStatus, Parcel
from app.simulation.city_network import km_to_latlon


# Deterministic specification:
# (parcel_id, x_km, y_km, zone, address, customer, win_start, win_end, service_min, priority, penalty, weight_kg)
_PARCEL_SPECS = [
    ("P01", 4.2, 4.6, "CENTRAL_FOG_BELT", "114 Meridian Plaza (Sim)", "Alder Clinic", 0.0, 40.0, 4.0, 3, 120.0, 2.4),
    ("P02", 3.4, 5.3, "CENTRAL_FOG_BELT", "208 Cedar Arch (Sim)", "K. Verma", 0.0, 55.0, 3.5, 2, 75.0, 1.8),
    ("P03", 2.9, 6.0, "MIDTOWN_RIDGE", "49 Ridgeview Ter (Sim)", "N. Takahashi", 10.0, 68.0, 4.0, 2, 80.0, 3.1),
    ("P04", 1.8, 7.2, "NORTH_HARBOR", "712 Pierpoint Way (Sim)", "Harbor Labs", 15.0, 82.0, 4.5, 3, 130.0, 4.0),
    ("P05", 3.8, 7.9, "NORTH_HARBOR", "330 Beacon St (Sim)", "S. Alverez", 20.0, 95.0, 3.5, 1, 50.0, 1.5),
    ("P06", 5.8, 7.4, "EAST_INDUSTRIAL", "890 Foundry Rd (Sim)", "Apex Robotics", 25.0, 110.0, 4.0, 2, 85.0, 5.2),
    ("P07", 7.1, 8.3, "EAST_INDUSTRIAL", "940 Turbine Ave (Sim)", "J. Okafor", 35.0, 128.0, 4.0, 2, 90.0, 2.2),
    ("P08", 8.6, 8.9, "EAST_INDUSTRIAL", "1055 Silicon Blvd (Sim)", "Helios Biotech", 45.0, 145.0, 4.5, 3, 145.0, 3.4),
    ("P09", 6.4, 5.8, "CENTRAL_FOG_BELT", "418 Amberwood Ave (Sim)", "M. Chen", 50.0, 155.0, 3.5, 1, 55.0, 1.2),
    ("P10", 5.3, 4.1, "CENTRAL_FOG_BELT", "502 Lantern Ln (Sim)", "Civic Pharmacy", 55.0, 148.0, 4.0, 3, 150.0, 2.0),
    ("P11", 7.9, 6.2, "EAST_INDUSTRIAL", "615 Forge Ct (Sim)", "R. Lindqvist", 60.0, 172.0, 3.5, 2, 80.0, 2.7),
    ("P12", 8.9, 4.4, "WESTBRIDGE_CANAL", "77 Canal Wharf (Sim)", "Westbridge Med", 70.0, 165.0, 4.0, 3, 140.0, 3.8),
    ("P13", 8.3, 2.8, "WESTBRIDGE_CANAL", "190 Lockgate Dr (Sim)", "D. Kowalski", 80.0, 195.0, 3.5, 1, 50.0, 1.9),
    ("P14", 6.9, 2.0, "SOUTHGATE_LOOP", "301 Southgate Pkwy (Sim)", "Veloce Freight", 85.0, 188.0, 4.5, 3, 135.0, 4.5),
    ("P15", 5.4, 1.4, "SOUTHGATE_LOOP", "422 Ring Rd S (Sim)", "A. Patel", 90.0, 215.0, 3.5, 1, 45.0, 1.4),
    ("P16", 3.9, 1.9, "SOUTHGATE_LOOP", "588 Cypress Loop (Sim)", "E. Moreau", 100.0, 228.0, 4.0, 2, 85.0, 2.3),
    ("P17", 2.7, 2.6, "SOUTHGATE_LOOP", "640 Verbena St (Sim)", "Southside Optics", 105.0, 240.0, 4.0, 2, 90.0, 2.8),
    ("P18", 1.3, 3.7, "MIDTOWN_RIDGE", "112 Quarry Hill (Sim)", "T. Nguyen", 110.0, 255.0, 3.5, 1, 55.0, 1.6),
    ("P19", 2.2, 4.7, "MIDTOWN_RIDGE", "265 Crestline Ave (Sim)", "Ridge Diagnostics", 120.0, 245.0, 4.5, 3, 130.0, 3.0),
    ("P20", 1.1, 5.9, "MIDTOWN_RIDGE", "389 Timberline Rd (Sim)", "L. Rossi", 130.0, 278.0, 3.5, 1, 50.0, 2.1),
    ("P21", 2.4, 8.6, "NORTH_HARBOR", "804 Breakwater Rd (Sim)", "Port Authority", 140.0, 295.0, 4.5, 2, 95.0, 3.7),
    ("P22", 4.6, 8.9, "NORTH_HARBOR", "910 Lighthouse Pt (Sim)", "C. Bennett", 150.0, 310.0, 3.5, 1, 55.0, 1.7),
    ("P23", 6.2, 9.1, "EAST_INDUSTRIAL", "1120 Logistics Way (Sim)", "Northstar Print", 160.0, 325.0, 4.0, 2, 85.0, 4.1),
    ("P24", 7.8, 7.2, "EAST_INDUSTRIAL", "742 Dynamo St (Sim)", "G. Haddad", 170.0, 340.0, 3.5, 1, 60.0, 2.0),
    ("P25", 9.2, 5.6, "WESTBRIDGE_CANAL", "230 Marina Overlook (Sim)", "B. Sorensen", 180.0, 355.0, 4.0, 2, 85.0, 2.6),
    ("P26", 8.1, 1.2, "WESTBRIDGE_CANAL", "405 Tidewater Blvd (Sim)", "Canal Dental", 190.0, 368.0, 4.0, 3, 125.0, 2.9),
    ("P27", 6.1, 3.0, "SOUTHGATE_LOOP", "512 Oakridge Ct (Sim)", "P. Morales", 200.0, 385.0, 3.5, 1, 55.0, 1.3),
    ("P28", 4.5, 3.6, "CENTRAL_FOG_BELT", "180 Fogline Way (Sim)", "Mercy Lab Annex", 210.0, 345.0, 4.5, 3, 145.0, 3.2),
    ("P29", 3.1, 3.9, "MIDTOWN_RIDGE", "295 Summit Cir (Sim)", "H. Sato", 220.0, 405.0, 3.5, 1, 60.0, 1.8),
    ("P30", 4.9, 6.3, "CENTRAL_FOG_BELT", "350 Lantern Hub N (Sim)", "Metro Archive", 230.0, 425.0, 4.0, 2, 95.0, 2.5),
]


def build_simulated_parcels() -> List[Parcel]:
    """Return a fresh copy of the deterministic 30-parcel simulated dataset."""
    parcels: List[Parcel] = []
    for (
        pid,
        x_km,
        y_km,
        zone,
        address,
        customer,
        w_start,
        w_end,
        service_min,
        priority,
        penalty,
        weight_kg,
    ) in _PARCEL_SPECS:
        lat, lon = km_to_latlon(x_km, y_km)
        parcel = Parcel(
            parcel_id=pid,
            latitude=lat,
            longitude=lon,
            x_km=x_km,
            y_km=y_km,
            zone=zone,
            address_label=address,
            customer_name=customer,
            time_window_start=w_start,
            time_window_end=w_end,
            service_time=service_min,
            delivery_priority=priority,
            late_delivery_penalty=penalty,
            delivery_status=DeliveryStatus.PENDING,
            weight_kg=weight_kg,
        )
        parcel.validate()
        parcels.append(parcel)
    return parcels

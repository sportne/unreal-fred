"""Paired street views. Across runs toward Sophia, along runs toward Amelia."""

from math import atan2, degrees, sqrt


# The local axes follow William and Caroline, with their crossing at zero.
def en(across, along):
    return (2 * across - along) / sqrt(5), (across + 2 * along) / sqrt(5)


def cameras():
    from street_ground import ground

    result = {}

    def view(key, u, v, to_u, to_v, pitch=6, eye=1.7):
        x, y = en(u, v)
        a, b = en(to_u, to_v)
        z = ground(x * 100, -y * 100)
        yaw = degrees(atan2(y - b, a - x))
        result[key] = (
            f"{100 * x:.2f} {-100 * y:.2f} {z + 100 * eye - 64:.2f} {pitch:g} {yaw:.3f} 0"
        )

    view("Across", 28, -97, -6, 75, -32, 102)
    view("William", -89, -3, -47, 11)
    view("Bank", -104, -9, -83, 16, 11)
    view("WilliamShops", -47, -4, -40, 11, 10)
    view("Shop", -55, 6.9, -52, 12, 4)
    view("WilliamCorner", 4, -4, -15, 15, 9)
    view("Princess", -103, 15, -86, 47)
    view("Spire", -104, 65, -83, 102, 17)
    view("Baptist", -109, 101, -86, 101, 16)
    view("Amelia", -109, 125, -73, 109, 8)
    view("Garden", -41, 121, -34, 103, -2)
    view("GardenGate", -34.7, 112.8, -32, 101, -7)
    view("GardenHigh", -54, 132, -41, 104, -25, 15)
    view("Annex", 4, 82, -10, 81, 10)
    view("CarolineWest", 3, 22, -10, 41)
    view("Caroline", -3, 7, 10, 37, 8)
    view("Cupola", -6, 18, 16, 18, 9)
    view("Gables", -4, 59, 10, 64, 10)
    view("Turret", -3, 115, 9, 99, 9)
    view("CornerNorth", 21, 126, 10, 108, 9)
    view("SophiaNorth", 101, 110, 92, 67, 0)
    view("LotHigh", 111, 112, 64, 79, -31, 39)
    view("Lawn", 58, 49, 74, 37, -4)
    view("Bridge", 94, -4, 75, 12, 4)
    view("WilliamEast", 16, 4, 43, -10, 4)
    view("Exchange", -6, 5, 15, -19, 6)
    view("RiverRow", -2, -76, 10, -41, 7)
    view("Terrace", -5, -62, 12, -65, 11)
    view("Pharmacy", -7, -122, 11, -104, 6)
    view("George", 19, -124, 49, -111, 3)
    view("Blossom", 92, -125, 68, -105, 2)
    view("Sophia", 101, -96, 86, -62, 4)
    view("Wharf", 106, -53, 86, -53, 9)
    view("RiverHigh", 195, -6, 0, -2, -48, 175)
    return result

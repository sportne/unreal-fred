"""Original road component inventory for the regional R16 material overrides."""

from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/R16/deck"
DEST = "/Game/World/Regional/StreetFinish"
MATERIAL = DEST + "/M_R16_Deck"
LEVEL = "/Game/World/Regional/L_RegionalStream"
PARENT = "/Game/World/WilliamPilot/Materials/MI_WP_road_1ffa9ec07b8006bf"
SOURCE_SHA = "ea6a4a9e56a8002dacba4a02e951a49b52d738a1495f52318197bd99c8e7eb7e"
ASPHALT = "/Game/MarketSquare/Streets/MI_3M_Asphalt"
MAPS = (DEST + "/T_R16_Asphalt_C", DEST + "/T_R16_Asphalt_N")
EXTERNAL = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/"
# Actor label -> mesh, actor package, origin (cm), pre-install actor hash, immutable mesh hash.
ROADS = {
    "SM_WP_C1_road_block": (
        "/Game/World/WilliamPilot/Meshes/SM_WP_C1_road_block_3961499a6f00b7bd",
        EXTERNAL + "4/FU/O6ZHJXJ5RTDNKGT0A46YNF", (0, 0, -1000),
        "c896b7a8bd627a6c2fa694c61e6b7a9263fb7b9e3589c61f71efd558ccfcbe44",
        "f0adcafacf3452e3a348e3f9f584a1f09ba41bfa6e87ee64ffb040b914e16bde"),
    "SM_WP_C2_road_block": (
        "/Game/World/C2/Meshes/SM_WP_C2_road_block_e313546faa2e2e92",
        EXTERNAL + "2/SG/ZGELNT0MPFONSJ6M0CYHTJ", (0, 0, -1000),
        "b5e9934760ed2464b4ec9f3a0034ffd932b156e73d85ef3c20439b9b8511be61",
        "1c5cbf3d55199799281b14d4e2148c7a6a17fdfd77ab864483de1994447c7db0"),
    "SM_WP_C306_road_block": (
        "/Game/World/C3/C306/Meshes/SM_WP_C306_road_block_6b42189ef570f6cb",
        EXTERNAL + "4/8B/LG62VHP8GGL09HPIHSGDHV", (-500000, 300000, -1000),
        "138090c238b5d0c16f54195fad02790c387b3c5c50361801fae0b32ef7a56417",
        "59ac0f2d8f702756a75294a85104aee5b482d91bc1a2ea1a41162ed0f4ae0f58"),
    "SM_WP_C313_road_block": (
        "/Game/World/C3/C313/Meshes/SM_WP_C313_road_block_a686a656cc6f5636",
        EXTERNAL + "C/CM/1Z01RV9MFB1KQC1X539FWC", (-300000, 100000, -1000),
        "a613f37049faaacf25abe5978347f9895cf9045d1ac36261298eddad48619d8c",
        "c448f4a9cfa93a30a20688b59dff0eb64e1db40fe6c2acf96dc941ad037f0766"),
    "SM_WP_C314_road_block": (
        "/Game/World/C3/C314/Meshes/SM_WP_C314_road_block_e02dd4089897b554",
        EXTERNAL + "B/0A/S161P7KFO9NO4LM8F5IPLT", (-100000, 100000, -1000),
        "135410eaf30a6ffe9f09ed03c91ec8965a95d93670ce815563781bd5a8737cd4",
        "de7630845b81f5aafcca36662b7cc523a77cafc0466fc2af6c92c5b2514b6328"),
    "SM_WP_C315_road_block": (
        "/Game/World/C3/C315/Meshes/SM_WP_C315_road_block_87f6e4f2e39c577c",
        EXTERNAL + "0/4C/PA2JCIGFFB92BVKAP5GZUG", (100000, 100000, -1000),
        "d31a04d483e3088c07a1f03aa8b278932e9ae654871b4b27c290fe92a1184599",
        "47d462d8cb72f88d3245b5ac444f640165fe819cc9738517b6009745029a8ddd"),
    "SM_WP_C319_road_block": (
        "/Game/World/C3/C319/Meshes/SM_WP_C319_road_block_e9db8b68c1c661dc",
        EXTERNAL + "B/SM/11KH8R9EEKNXCF5A5A1RT1", (-300000, -100000, -1000),
        "1f022926cb6cbefbc19999c1d6b51302d32c20c08103025b98d0ec0ed361ac3a",
        "079891290369a27534dcb0855f01c75011993af1112b3dd411df1a47587c8386"),
    "SM_WP_C320_road_block": (
        "/Game/World/C3/C320/Meshes/SM_WP_C320_road_block_17904779e5b2fcd1",
        EXTERNAL + "A/Z7/0RETYKKR1HGJ6JK10XZ1KE", (-100000, -100000, -1000),
        "e35adb82f1fd81c3074d11f6dbc8e1a42e17a54b54139d46722a6a75c047e40b",
        "e2eec8bb34d93ba26d65e7777c6ab0a2dd5808985a9f79b3be08c60ac615a837"),
    "SM_WP_C321_road_block": (
        "/Game/World/C3/C321/Meshes/SM_WP_C321_road_block_ee2d8acf0ad7221e",
        EXTERNAL + "0/JR/LP2LDLPVVY5NJZXJCMNGLW", (100000, -100000, -1000),
        "35b8f7b3f2e8dc184ac121fb261f4be8fa5b82b67607d87b505eaef0d76ace89",
        "1f52caf2bef0d375a4561306301d8026fea51168e437eb58e82d4b5a566a8af3"),
    "SM_WP_C325_road_block": (
        "/Game/World/C3/C325/Meshes/SM_WP_C325_road_block_0f22f4297ae78337",
        EXTERNAL + "C/FN/OAPFFHXUXWURPU6SQK3B7O", (-300000, -300000, -1000),
        "c38504df9b7267b6b008872fb9b1b2582e0e4e00127f06790cb9448aa1570da9",
        "78698e842f5799488fbcb364554c7e70d20d1242e4a259229d9dbd25a53f6c78"),
    "SM_WP_C326_road_block": (
        "/Game/World/C3/C326/Meshes/SM_WP_C326_road_block_efc614b620fe33e1",
        EXTERNAL + "8/42/XFJOJF5IF2S30NRCRFXDWL", (-100000, -300000, -1000),
        "2d82e676949f67417339f4d68cad21402b3171dbb5648e6d899497b90cdd644d",
        "42382dd70addad7f91bc414fb9690abb6009bada01e120f8753895c7fc8e5404"),
}


def file(package):
    assert package.startswith("/Game/")
    path = ROOT / "Content" / (package[6:] + ".uasset")
    assert path.resolve() == path
    return path


def digest(package):
    return sha256(file(package).read_bytes()).hexdigest()

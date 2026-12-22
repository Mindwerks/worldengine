import numpy

from worldengine.compiled import compiled
from worldengine.drawing_functions import draw_ancientmap, draw_rivers_on_image
from worldengine.image_io import PNGWriter

# -------------
# Helper values
# -------------

### For draw_satellite ###
# a random value between -NOISE_RANGE and NOISE_RANGE will be added to the rgb of each pixel
NOISE_RANGE = 15

# These are arbitrarily-chosen elevation cutoffs for 4 different height levels.
# Some color modifiers will be applied at each level
HIGH_MOUNTAIN_ELEV = 215
MOUNTAIN_ELEV = 175
HIGH_HILL_ELEV = 160
HILL_ELEV = 145

# These are rgb color values which will be added to the noise,
# if the elevation is greater than the height specified
# These are not cumulative
HIGH_MOUNTAIN_NOISE_MODIFIER = (10, 6, 10)
MOUNTAIN_NOISE_MODIFIER = (-4, -12, -4)
HIGH_HILL_NOISE_MODIFIER = (-3, -10, -3)
HILL_NOISE_MODIFIER = (-2, -6, -2)

# This is the base "mountain color".
# Elevations above this size will have their colors interpolated with this
# color in order to give a more mountainous appearance
MOUNTAIN_COLOR = (50, 57, 28)

# If a tile is a river or a lake, the color of the tile will change by this amount
RIVER_COLOR_CHANGE = (-12, -12, 4)
LAKE_COLOR_CHANGE = (-12, -12, 10)

# The normalized (0-255) value of an elevation of a tile gets divided by this amount,
# and added to a tile's color
BASE_ELEVATION_INTENSITY_MODIFIER = 10

# How many tiles to average together when comparing this tile's elevation to the previous tiles.
SAT_SHADOW_SIZE = 5
# How much to multiply the difference in elevation between this tile and the previous tile
# Higher will result in starker contrast between high and low areas.
SAT_SHADOW_DISTANCE_MULTIPLIER = 9

### end values for draw_satellite ###


_biome_colors = {
    "ocean": (23, 94, 145),
    "sea": (23, 94, 145),
    "ice": (255, 255, 255),
    "subpolar dry tundra": (128, 128, 128),
    "subpolar moist tundra": (96, 128, 128),
    "subpolar wet tundra": (64, 128, 128),
    "subpolar rain tundra": (32, 128, 192),
    "polar desert": (192, 192, 192),
    "boreal desert": (160, 160, 128),
    "cool temperate desert": (192, 192, 128),
    "warm temperate desert": (224, 224, 128),
    "subtropical desert": (240, 240, 128),
    "tropical desert": (255, 255, 128),
    "boreal rain forest": (32, 160, 192),
    "cool temperate rain forest": (32, 192, 192),
    "warm temperate rain forest": (32, 224, 192),
    "subtropical rain forest": (32, 240, 176),
    "tropical rain forest": (32, 255, 160),
    "boreal wet forest": (64, 160, 144),
    "cool temperate wet forest": (64, 192, 144),
    "warm temperate wet forest": (64, 224, 144),
    "subtropical wet forest": (64, 240, 144),
    "tropical wet forest": (64, 255, 144),
    "boreal moist forest": (96, 160, 128),
    "cool temperate moist forest": (96, 192, 128),
    "warm temperate moist forest": (96, 224, 128),
    "subtropical moist forest": (96, 240, 128),
    "tropical moist forest": (96, 255, 128),
    "warm temperate dry forest": (128, 224, 128),
    "subtropical dry forest": (128, 240, 128),
    "tropical dry forest": (128, 255, 128),
    "boreal dry scrub": (128, 160, 128),
    "cool temperate desert scrub": (160, 192, 128),
    "warm temperate desert scrub": (192, 224, 128),
    "subtropical desert scrub": (208, 240, 128),
    "tropical desert scrub": (224, 255, 128),
    "cool temperate steppe": (128, 192, 128),
    "warm temperate thorn scrub": (160, 224, 128),
    "subtropical thorn woodland": (176, 240, 128),
    "tropical thorn woodland": (192, 255, 128),
    "tropical very dry forest": (160, 255, 128),
}

# These colors are used when drawing the satellite view map
# The rgb values were hand-picked from an actual high-resolution
# satellite map of earth. However, many values are either too similar
# to each other or otherwise need to be updated. It is recommended that
# further research go into these values, making sure that each rgb is
# actually picked from a region on earth that has the matching biome
_biome_satellite_colors = {
    "ocean": (23, 94, 145),
    "sea": (23, 94, 145),
    "ice": (255, 255, 255),
    "subpolar dry tundra": (186, 199, 206),
    "subpolar moist tundra": (186, 195, 202),
    "subpolar wet tundra": (186, 195, 204),
    "subpolar rain tundra": (186, 200, 210),
    "polar desert": (182, 195, 201),
    "boreal desert": (132, 146, 143),
    "cool temperate desert": (183, 163, 126),
    "warm temperate desert": (166, 142, 104),
    "subtropical desert": (205, 181, 137),
    "tropical desert": (203, 187, 153),
    "boreal rain forest": (21, 29, 8),
    "cool temperate rain forest": (25, 34, 15),
    "warm temperate rain forest": (19, 28, 7),
    "subtropical rain forest": (48, 60, 24),
    "tropical rain forest": (21, 38, 6),
    "boreal wet forest": (6, 17, 11),
    "cool temperate wet forest": (6, 17, 11),
    "warm temperate wet forest": (44, 48, 19),
    "subtropical wet forest": (23, 36, 10),
    "tropical wet forest": (23, 36, 10),
    "boreal moist forest": (31, 39, 18),
    "cool temperate moist forest": (31, 39, 18),
    "warm temperate moist forest": (36, 42, 19),
    "subtropical moist forest": (23, 31, 10),
    "tropical moist forest": (24, 36, 11),
    "warm temperate dry forest": (52, 51, 30),
    "subtropical dry forest": (53, 56, 30),
    "tropical dry forest": (54, 60, 30),
    "boreal dry scrub": (73, 70, 61),
    "cool temperate desert scrub": (80, 58, 44),
    "warm temperate desert scrub": (92, 81, 49),
    "subtropical desert scrub": (68, 57, 35),
    "tropical desert scrub": (107, 87, 60),
    "cool temperate steppe": (95, 82, 50),
    "warm temperate thorn scrub": (77, 81, 48),
    "subtropical thorn woodland": (27, 40, 12),
    "tropical thorn woodland": (40, 62, 15),
    "tropical very dry forest": (87, 81, 49),
}

# ----------------
# Helper functions
# ----------------


@compiled
def _elevation_color(elevation, sea_level=1.0):
    """
    Calculate color based on elevation
    :param elevation:
    :return:
    """
    # TODO: Write me in a way that is more speaking and uses less magic numbers.
    color_step = 1.5
    if sea_level is None:
        sea_level = -1
    if elevation < sea_level / 2:
        elevation /= sea_level
        return 0.0, 0.0, 0.75 + 0.5 * elevation
    elif elevation < sea_level:
        elevation /= sea_level
        return 0.0, 2 * (elevation - 0.5), 1.0
    else:
        elevation -= sea_level
        if elevation < 1.0 * color_step:
            return (0.0, 0.5 + 0.5 * elevation / color_step, 0.0)
        elif elevation < 1.5 * color_step:
            return 2 * (elevation - 1.0 * color_step) / color_step, 1.0, 0.0
        elif elevation < 2.0 * color_step:
            return 1.0, 1.0 - (elevation - 1.5 * color_step) / color_step, 0.0
        elif elevation < 3.0 * color_step:
            return (
                1.0 - 0.5 * (elevation - 2.0 * color_step) / color_step,
                0.5 - 0.25 * (elevation - 2.0 * color_step) / color_step,
                0.0,
            )
        elif elevation < 5.0 * color_step:
            return (
                0.5 - 0.125 * (elevation - 3.0 * color_step) / (2 * color_step),
                0.25 + 0.125 * (elevation - 3.0 * color_step) / (2 * color_step),
                0.375 * (elevation - 3.0 * color_step) / (2 * color_step),
            )
        elif elevation < 8.0 * color_step:
            return (
                0.375 + 0.625 * (elevation - 5.0 * color_step) / (3 * color_step),
                0.375 + 0.625 * (elevation - 5.0 * color_step) / (3 * color_step),
                0.375 + 0.625 * (elevation - 5.0 * color_step) / (3 * color_step),
            )
        else:
            elevation -= 8.0 * color_step
            while elevation > 2.0 * color_step:
                elevation -= 2.0 * color_step
            return 1.0, 1 - elevation / 4.0, 1.0


@compiled
def _sature_color(color):
    r, g, b = color
    if r < 0:
        r = 0.0
    if r > 1.0:
        r = 1.0
    if g < 0:
        g = 0.0
    if g > 1.0:
        g = 1.0
    if b < 0:
        b = 0.0
    if b > 1.0:
        b = 1.0
    return r, g, b


@compiled
def elevation_color(elevation, sea_level=1.0):
    return _sature_color(_elevation_color(elevation, sea_level))


@compiled
def _elevation_colors(elevation, sea_level):
    height, width = elevation.shape
    colors = numpy.full((height, width, 4), 255, dtype=numpy.uint8)
    for y in range(height):
        for x in range(width):
            r, g, b = elevation_color(elevation[y, x], sea_level)
            colors[y, x, 0] = int(r * 255)
            colors[y, x, 1] = int(g * 255)
            colors[y, x, 2] = int(b * 255)
    return colors


def _paint(target, colors, where=None):
    """colors has the RGBA values for every pixel, a target only needs to have set_pixel"""
    if where is None:
        where = numpy.ones(colors.shape[:2], dtype=bool)
    if isinstance(target, PNGWriter):
        target.array[where] = colors[where]
        return
    for y, x in numpy.argwhere(where).tolist():
        target.set_pixel(x, y, tuple(colors[y, x].tolist()))


def _opaque(rgb):
    return numpy.concatenate([rgb, numpy.full((*rgb.shape[:-1], 1), 255, dtype=rgb.dtype)], axis=-1)


def _opaque_gray(values):
    return _opaque(numpy.stack([values] * 3, axis=-1))


def _biome_rgb(world, colors_by_biome):
    index_by_biome = {biome: i for i, biome in enumerate(colors_by_biome)}
    biome = world.layers["biome"].data
    indices = numpy.array([index_by_biome[name] for name in biome.ravel().tolist()]).reshape(biome.shape)
    return numpy.array(list(colors_by_biome.values()))[indices]


def get_normalized_elevation_array(world):
    """Convert raw elevation into normalized values between 0 and 255,
    and return a numpy array of these values"""

    e = world.layers["elevation"].data
    ocean = world.layers["ocean"].data

    mask = numpy.ma.array(e, mask=ocean)  # only land
    min_elev_land = mask.min()
    max_elev_land = mask.max()
    elev_delta_land = (max_elev_land - min_elev_land) or 1.0  # flat land

    mask = numpy.ma.array(e, mask=numpy.logical_not(ocean))  # only ocean
    min_elev_sea = mask.min()
    max_elev_sea = mask.max()
    elev_delta_sea = (max_elev_sea - min_elev_sea) or 1.0  # flat sea floor

    c = numpy.empty(e.shape, dtype=numpy.float64)
    c[numpy.invert(ocean)] = (e[numpy.invert(ocean)] - min_elev_land) * 127 / elev_delta_land + 128
    c[ocean] = (e[ocean] - min_elev_sea) * 127 / elev_delta_sea
    c = numpy.rint(c).astype(dtype=numpy.int32)  # proper rounding

    return c


def _satellite_rgb(world, elevation, rng):
    """This is the "business logic" for determining the base biome color in satellite view.
    This includes generating some "noise" at each spot in a pixel's rgb value, potentially
    modifying the noise based on elevation, and finally incorporating this with the base biome color.

    The basic rules regarding noise generation are:
    - Oceans have no noise added
    - land tiles start with noise somewhere inside (-NOISE_RANGE, NOISE_RANGE) for each rgb value
    - land tiles with high elevations further modify the noise by set amounts (to drain some of the
      color and make the map look more like mountains)

    The biome's base color may be interpolated with a predefined mountain brown color if the elevation is high enough.

    Finally, the noise plus the biome color are added and returned.

    elevation has to be normalized to values between 0 and 255
    rng refers to an instance of a random number generator used to draw the random samples needed by this function.
    """
    land = numpy.invert(world.layers["ocean"].data)
    colors = _biome_rgb(world, _biome_satellite_colors)

    noise = numpy.zeros(colors.shape, dtype=int)
    noise[land] = rng.randint(-NOISE_RANGE, NOISE_RANGE, size=(numpy.count_nonzero(land), 3))

    upper_limit = numpy.inf
    for lower_limit, noise_modifier in (
        (HIGH_MOUNTAIN_ELEV, HIGH_MOUNTAIN_NOISE_MODIFIER),
        (MOUNTAIN_ELEV, MOUNTAIN_NOISE_MODIFIER),
        (HIGH_HILL_ELEV, HIGH_HILL_NOISE_MODIFIER),
        (HILL_ELEV, HILL_NOISE_MODIFIER),
    ):
        tiles = land & (elevation > lower_limit) & (elevation <= upper_limit)
        noise[tiles] = numpy.clip(noise[tiles] + noise_modifier, 0, 255)
        upper_limit = lower_limit

    # tint the terrain of mountains
    mountains = land & (elevation > MOUNTAIN_ELEV)
    colors[mountains] = (colors[mountains] + MOUNTAIN_COLOR) // 2

    # There is also a minor base modifier to the pixel's rgb value based on height
    base_elevation_modifier = elevation // BASE_ELEVATION_INTENSITY_MODIFIER
    return numpy.clip(colors + noise + base_elevation_modifier[:, :, numpy.newaxis], 0, 255)


@compiled
def _smooth(rgb, smooth_mask):
    """Average each tile with its neighbours, of which the ones above and to the left are smoothed already"""
    height, width = smooth_mask.shape
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            if not smooth_mask[y, x]:
                continue
            for channel in range(3):
                total = 0
                count = 0
                for ny in range(y - 1, y + 2):
                    for nx in range(x - 1, x + 2):
                        if smooth_mask[ny, nx]:
                            total += rgb[ny, nx, channel]
                            count += 1
                rgb[y, x, channel] = total // count


# ----------------------
# Draw on generic target
# ----------------------


def draw_simple_elevation(world, sea_level, target):
    """This function can be used on a generic canvas (either an image to save
    on disk or a canvas part of a GUI)
    """
    e = world.layers["elevation"].data
    c = numpy.empty(e.shape, dtype=numpy.float64)

    has_ocean = not (
        sea_level is None or world.layers["ocean"].data is None or not world.layers["ocean"].data.any()
    )  # or 'not any ocean'
    mask_land = numpy.ma.array(e, mask=world.layers["ocean"].data if has_ocean else False)  # only land

    min_elev_land = mask_land.min()
    max_elev_land = mask_land.max()
    elev_delta_land = ((max_elev_land - min_elev_land) / 11.0) or 1.0  # flat land

    if has_ocean:
        land = numpy.logical_not(world.layers["ocean"].data)
        mask_ocean = numpy.ma.array(e, mask=land)  # only ocean
        min_elev_sea = mask_ocean.min()
        max_elev_sea = mask_ocean.max()
        elev_delta_sea = (max_elev_sea - min_elev_sea) or 1.0  # flat sea floor

        c[world.layers["ocean"].data] = (e[world.layers["ocean"].data] - min_elev_sea) / elev_delta_sea
        c[land] = ((e[land] - min_elev_land) / elev_delta_land) + 1
    else:
        c = ((e - min_elev_land) / elev_delta_land) + 1

    normalized_sea_level = None if sea_level is None else 1.0
    _paint(target, _elevation_colors(numpy.ma.getdata(c), normalized_sea_level))


def draw_riversmap(world, target):
    _paint(target, _opaque_gray(numpy.where(world.layers["ocean"].data, 255, 0)))

    draw_rivers_on_image(world, target, factor=1)


def draw_grayscale_heightmap(world, target):
    _paint(target, _opaque_gray(get_normalized_elevation_array(world)))


def draw_satellite(world, target):
    """This draws a "satellite map" - a view of the generated planet as it may look from space"""

    # Get an elevation mask where heights are normalized between 0 and 255
    elevation_mask = get_normalized_elevation_array(world)
    smooth_mask = numpy.invert(
        world.layers["ocean"].data
    )  # all land shall be smoothed (other tiles can be included by setting them to True)

    rng = numpy.random.RandomState(
        world.seed
    )  # create our own random generator; necessary for now to make the tests reproducible, even though it is a bit ugly

    land = numpy.invert(world.layers["ocean"].data)
    rgb = _satellite_rgb(world, elevation_mask, rng)

    # Paint frozen areas.
    ice_color_variation = 30  # 0 means perfectly white ice; must be in [0, 255]; only affects R- and G-channel
    frozen = world.layers["icecap"].data > 0.0
    smooth_mask[frozen] = True  # smooth the frozen areas, too
    variation = rng.randint(0, ice_color_variation, size=numpy.count_nonzero(frozen))
    rgb[frozen, 0] = rgb[frozen, 1] = 255 - ice_color_variation + variation
    rgb[frozen, 2] = 255

    # smooth transitions between biomes
    _smooth(rgb, smooth_mask)

    ## After smoothing, draw rivers
    rivers = land & (world.layers["river_map"].data > 0.0)
    rgb[rivers] = numpy.clip(rgb[rivers] + RIVER_COLOR_CHANGE, 0, 255)
    lakes = land & (world.layers["lake_map"].data != 0)
    rgb[lakes] = numpy.clip(rgb[lakes] + LAKE_COLOR_CHANGE, 0, 255)

    # "Shade" the map by sending beams of light west to east, and increasing or decreasing value of pixel based on elevation difference
    # The average height of the previous n tiles, where n is the shadow size, going northwest to southeast
    elevation = world.layers["elevation"].data
    avg_prev_elev = numpy.trunc(
        sum(numpy.roll(elevation, (n, n), axis=(0, 1)) for n in range(1, SAT_SHADOW_SIZE + 1)) / SAT_SHADOW_SIZE
    )
    difference = numpy.trunc(elevation - avg_prev_elev).astype(int)
    shaded = numpy.zeros(land.shape, dtype=bool)
    inside = slice(SAT_SHADOW_SIZE - 1, -SAT_SHADOW_SIZE - 1)
    shaded[inside, inside] = land[inside, inside]

    # Amplify the difference and add it to the rgb of the tile.
    # This adds light to tiles higher that the previous average, and shadow
    # to tiles lower than the previous average
    light = difference[shaded] * SAT_SHADOW_DISTANCE_MULTIPLIER
    rgb[shaded] = numpy.clip(rgb[shaded] + light[:, numpy.newaxis], 0, 255)

    _paint(target, _opaque(rgb))


def draw_elevation(world, shadow, target):
    width = world.width
    height = world.height

    data = world.layers["elevation"].data
    ocean = world.layers["ocean"].data

    mask = numpy.ma.array(data, mask=ocean)

    min_elev = mask.min()
    max_elev = mask.max()
    elev_delta = (max_elev - min_elev) or 1.0  # flat land

    for y in range(height):
        for x in range(width):
            if ocean[y, x]:
                target.set_pixel(x, y, (0, 0, 255, 255))
            else:
                e = data[y, x]
                c = 255 - int(((e - min_elev) * 255) / elev_delta)
                if shadow and y > 2 and x > 2:
                    if data[y - 1, x - 1] > e:
                        c -= 15
                    if data[y - 2, x - 2] > e and data[y - 2, x - 2] > data[y - 1, x - 1]:
                        c -= 10
                    if (
                        data[y - 3, x - 3] > e
                        and data[y - 3, x - 3] > data[y - 1, x - 1]
                        and data[y - 3, x - 3] > data[y - 2, x - 2]
                    ):
                        c -= 5
                    if c < 0:
                        c = 0
                target.set_pixel(x, y, (c, c, c, 255))


def draw_ocean(ocean, target):
    _paint(target, numpy.where(ocean[:, :, numpy.newaxis], (0, 0, 255, 255), (0, 255, 255, 255)))


def draw_precipitation(world, target, black_and_white=False):
    # FIXME we are drawing humidity, not precipitations
    if black_and_white or not world.has_humidity():
        low = world.precipitation.min()
        high = world.precipitation.max()
        floor = 0
        ceiling = 255  # could be changed into 16 Bit grayscale easily

        colors = numpy.interp(world.precipitation, [low, high], [floor, ceiling])
        colors = numpy.rint(colors).astype(dtype=numpy.int32)  # proper rounding
        _paint(target, _opaque_gray(colors))
    else:
        zones = world.humidity_zones()
        colors = numpy.array([(0, min(32 * i, 255), min(32 * i, 255), 255) for i in range(1, 9)])
        _paint(target, colors[zones], where=zones >= 0)


def draw_world(world, target):
    width = world.width
    height = world.height

    for y in range(height):
        for x in range(width):
            if world.is_land((x, y)):
                biome = world.biome_at((x, y))
                target.set_pixel(x, y, _biome_colors[biome.name()])
            else:
                c = int(world.layers["sea_depth"].data[y, x] * 200 + 50)
                target.set_pixel(x, y, (0, 0, 255 - c, 255))


def draw_temperature_levels(world, target, black_and_white=False):
    if black_and_white:
        low = world.temperature_thresholds()[0][1]
        high = world.temperature_thresholds()[5][1]
        floor = 0
        ceiling = 255  # could be changed into 16 Bit grayscale easily

        colors = numpy.interp(world.temperature, [low, high], [floor, ceiling])
        colors = numpy.rint(colors).astype(dtype=numpy.int32)  # proper rounding
        _paint(target, _opaque_gray(colors))
    else:
        zones = world.temperature_zones()
        colors = numpy.array(
            [
                (0, 0, 255, 255),
                (42, 0, 213, 255),
                (85, 0, 170, 255),
                (128, 0, 128, 255),
                (170, 0, 85, 255),
                (213, 0, 42, 255),
                (255, 0, 0, 255),
            ]
        )
        _paint(target, colors[zones], where=zones >= 0)


def draw_biome(world, target):
    _paint(target, _opaque(_biome_rgb(world, _biome_colors)))


def draw_scatter_plot(world, size, target):
    """This function can be used on a generic canvas (either an image to save
    on disk or a canvas part of a GUI)
    """

    # Find min and max values of humidity and temperature on land so we can
    # normalize temperature and humidity to the chart
    humid = numpy.ma.masked_array(world.layers["humidity"].data, mask=world.layers["ocean"].data)
    temp = numpy.ma.masked_array(world.layers["temperature"].data, mask=world.layers["ocean"].data)
    min_humidity = humid.min()
    max_humidity = humid.max()
    min_temperature = temp.min()
    max_temperature = temp.max()
    temperature_delta = max_temperature - min_temperature
    humidity_delta = max_humidity - min_humidity

    # set all pixels white
    for y in range(0, size):
        for x in range(0, size):
            target.set_pixel(x, y, (255, 255, 255, 255))

    # fill in 'bad' boxes with grey
    h_values = ["62", "50", "37", "25", "12"]
    t_values = [0, 1, 2, 3, 5]
    for loop in range(0, 5):
        h_min = (size - 1) * ((world.layers["humidity"].quantiles[h_values[loop]] - min_humidity) / humidity_delta)
        if loop != 4:
            h_max = (size - 1) * (
                (world.layers["humidity"].quantiles[h_values[loop + 1]] - min_humidity) / humidity_delta
            )
        else:
            h_max = size
        v_max = (size - 1) * (
            (world.layers["temperature"].thresholds[t_values[loop]][1] - min_temperature) / temperature_delta
        )
        if h_min < 0:
            h_min = 0
        if h_max > size:
            h_max = size
        if v_max < 0:
            v_max = 0
        if v_max > (size - 1):
            v_max = size - 1
        if h_max > 0 and h_min < size and v_max > 0:
            for y in range(int(h_min), int(h_max)):
                for x in range(0, int(v_max)):
                    target.set_pixel(x, (size - 1) - y, (128, 128, 128, 255))

    # draw lines based on thresholds
    for t in range(0, 6):
        v = (size - 1) * ((world.layers["temperature"].thresholds[t][1] - min_temperature) / temperature_delta)
        if 0 < v < size:
            for y in range(0, size):
                target.set_pixel(int(v), (size - 1) - y, (0, 0, 0, 255))
    ranges = ["87", "75", "62", "50", "37", "25", "12"]
    for p in ranges:
        h = (size - 1) * ((world.layers["humidity"].quantiles[p] - min_humidity) / humidity_delta)
        if 0 < h < size:
            for x in range(0, size):
                target.set_pixel(x, (size - 1) - int(h), (0, 0, 0, 255))

    # draw gamma curve
    curve_gamma = world.gamma_curve
    curve_bonus = world.curve_offset

    for x in range(0, size):
        y = (size - 1) * ((numpy.power((float(x) / (size - 1)), curve_gamma) * (1 - curve_bonus)) + curve_bonus)
        target.set_pixel(x, (size - 1) - int(y), (255, 0, 0, 255))

    # examine all cells in the map and if it is land get the temperature and
    # humidity for the cell.
    for y in range(world.height):
        for x in range(world.width):
            if world.is_land((x, y)):
                t = world.temperature_at((x, y))
                p = world.humidity_at((x, y))

                # get red and blue values depending on temperature and humidity
                if world.is_temperature_polar((x, y)):
                    r = 0
                elif world.is_temperature_alpine((x, y)):
                    r = 42
                elif world.is_temperature_boreal((x, y)):
                    r = 85
                elif world.is_temperature_cool((x, y)):
                    r = 128
                elif world.is_temperature_warm((x, y)):
                    r = 170
                elif world.is_temperature_subtropical((x, y)):
                    r = 213
                elif world.is_temperature_tropical((x, y)):
                    r = 255
                if world.is_humidity_superarid((x, y)):
                    b = 32
                elif world.is_humidity_perarid((x, y)):
                    b = 64
                elif world.is_humidity_arid((x, y)):
                    b = 96
                elif world.is_humidity_semiarid((x, y)):
                    b = 128
                elif world.is_humidity_subhumid((x, y)):
                    b = 160
                elif world.is_humidity_humid((x, y)):
                    b = 192
                elif world.is_humidity_perhumid((x, y)):
                    b = 224
                elif world.is_humidity_superhumid((x, y)):
                    b = 255

                # calculate x and y position based on normalized temperature and humidity
                nx = (size - 1) * ((t - min_temperature) / temperature_delta)
                ny = (size - 1) * ((p - min_humidity) / humidity_delta)

                target.set_pixel(int(nx), (size - 1) - int(ny), (r, 128, b, 255))


# -------------
# Draw on files
# -------------


def draw_simple_elevation_on_file(world, filename, sea_level):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_simple_elevation(world, sea_level, img)
    img.complete()


def draw_riversmap_on_file(world, filename):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_riversmap(world, img)
    img.complete()


def draw_grayscale_heightmap_on_file(world, filename):
    img = PNGWriter.grayscale_from_array(world.layers["elevation"].data, filename, scale_to_range=True)
    img.complete()


def draw_elevation_on_file(world, filename, shadow=True):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_elevation(world, shadow, img)
    img.complete()


def draw_ocean_on_file(ocean, filename):
    height, width = ocean.shape
    img = PNGWriter.rgba_from_dimensions(width, height, filename)
    draw_ocean(ocean, img)
    img.complete()


def draw_precipitation_on_file(world, filename, black_and_white=False):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_precipitation(world, img, black_and_white)
    img.complete()


def draw_world_on_file(world, filename):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_world(world, img)
    img.complete()


def draw_temperature_levels_on_file(world, filename, black_and_white=False):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_temperature_levels(world, img, black_and_white)
    img.complete()


def draw_biome_on_file(world, filename):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_biome(world, img)
    img.complete()


def draw_ancientmap_on_file(
    world,
    filename,
    resize_factor=1,
    sea_color=(212, 198, 169, 255),
    draw_biome=True,
    draw_rivers=True,
    draw_mountains=True,
    draw_outer_land_border=False,
    verbose=False,
):
    img = PNGWriter.rgba_from_dimensions(world.width * resize_factor, world.height * resize_factor, filename)
    draw_ancientmap(
        world, img, resize_factor, sea_color, draw_biome, draw_rivers, draw_mountains, draw_outer_land_border, verbose
    )
    img.complete()


def draw_scatter_plot_on_file(world, filename):
    img = PNGWriter.rgba_from_dimensions(512, 512, filename)
    draw_scatter_plot(world, 512, img)
    img.complete()


def draw_satellite_on_file(world, filename):
    img = PNGWriter.rgba_from_dimensions(world.width, world.height, filename)
    draw_satellite(world, img)
    img.complete()


def draw_icecaps_on_file(world, filename):
    img = PNGWriter.grayscale_from_array(world.layers["icecap"].data, filename, scale_to_range=True)
    img.complete()

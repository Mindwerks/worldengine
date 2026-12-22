import numpy

from worldengine.compiled import compiled


@compiled
def _spread_water(watermap, source, resistance):
    height, width = watermap.shape
    radius = resistance.shape[0] // 2
    values = numpy.zeros((height, width))
    for y in range(height):
        for x in range(width):
            if not source[y, x] or watermap[y, x] == 0:
                continue
            for ny in range(max(y - radius, 0), min(y + radius + 1, height)):
                for nx in range(max(x - radius, 0), min(x + radius + 1, width)):
                    values[ny, nx] += watermap[y, x] / resistance[ny - y + radius, nx - x + radius]
    return values


class IrrigationSimulation:
    @staticmethod
    def is_applicable(world):
        return world.has_watermap() and (not world.has_irrigation())

    def execute(self, world, seed):
        world.irrigation = self._calculate(world)

    @staticmethod
    def _calculate(world):
        radius = 10

        d = numpy.arange(-radius, radius + 1, 1, dtype=float)
        x, y = numpy.meshgrid(d, d)  # x/y distances to array center

        # calculate final matrix: ln(sqrt(x^2+y^2) + 1) + 1
        logs = numpy.log1p(numpy.sqrt(numpy.square(x) + numpy.square(y))) + 1

        return _spread_water(world.layers["watermap"].data, world.layers["ocean"].data, logs)

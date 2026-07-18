/**
 * Carbon emission factors (kg CO2 per passenger km) for FIFA 2026 travel modes.
 */
export const EMISSION_FACTORS: Record<string, number> = {
  walk: 0,
  metro: 0.028,
  bus: 0.068,
  rideshare: 0.170,
  car: 0.220
};

/**
 * Calculates carbon emissions generated for a specified distance and travel mode.
 */
export function calculateCarbonEmissions(distance: number, mode: string): number {
  const factor = EMISSION_FACTORS[mode] ?? 0;
  return distance * factor;
}

/**
 * Calculates carbon offset savings achieved by choosing green transit instead of a personal gas vehicle.
 */
export function calculateCarbonOffset(distance: number, mode: string): number {
  const current = calculateCarbonEmissions(distance, mode);
  const baseline = calculateCarbonEmissions(distance, 'car');
  return Math.max(0, baseline - current);
}

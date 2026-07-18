import { describe, it, expect } from 'vitest';
import { calculateCarbonEmissions, calculateCarbonOffset } from '../utils/sustainability';

describe('FIFA 2026 Sustainability Carbon Calculations', () => {
  it('should calculate correct emissions based on travel distance', () => {
    // 10km walking = 0 kg CO2
    expect(calculateCarbonEmissions(10, 'walk')).toBe(0);

    // 10km car = 10 * 0.220 = 2.2 kg CO2
    expect(calculateCarbonEmissions(10, 'car')).toBe(2.2);

    // 5km metro = 5 * 0.028 = 0.14 kg CO2
    expect(calculateCarbonEmissions(5, 'metro')).toBeCloseTo(0.14, 4);
  });

  it('should calculate correct carbon offsets relative to driving', () => {
    // Offset for walking instead of driving for 10km:
    // Baseline (car): 10 * 0.220 = 2.2
    // Current (walk): 10 * 0 = 0
    // Offset: 2.2 - 0 = 2.2 kg
    expect(calculateCarbonOffset(10, 'walk')).toBe(2.2);

    // Offset for metro instead of driving for 5km:
    // Baseline (car): 5 * 0.220 = 1.1
    // Current (metro): 5 * 0.028 = 0.14
    // Offset: 1.1 - 0.14 = 0.96 kg
    expect(calculateCarbonOffset(5, 'metro')).toBeCloseTo(0.96, 4);
  });

  it('should return 0 emissions for unknown transit modes', () => {
    expect(calculateCarbonEmissions(10, 'teleporter')).toBe(0);
  });
});

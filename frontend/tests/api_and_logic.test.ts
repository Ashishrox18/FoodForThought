import assert from "node:assert/strict";
import test from "node:test";

function computePerStudentSplit(
  itemsSubtotals: number[],
  deliveryFee: number,
  taxRate = 0.05
): { total: number; shares: number[] } {
  const activeCount = itemsSubtotals.filter((x) => x > 0).length;
  if (activeCount === 0) {
    return { total: 0, shares: itemsSubtotals.map(() => 0) };
  }
  const perDelivery = deliveryFee / activeCount;
  const shares = itemsSubtotals.map((sub) =>
    sub > 0 ? Number((sub + sub * taxRate + perDelivery).toFixed(2)) : 0
  );
  const total = Number(shares.reduce((a, b) => a + b, 0).toFixed(2));
  return { total, shares };
}

test("per-student bill split preserves total across active participants", () => {
  const { total, shares } = computePerStudentSplit([140, 160, 0], 35);
  assert.equal(shares[2], 0);
  assert.equal(shares[0], 164.5);
  assert.equal(shares[1], 185.5);
  assert.equal(total, 350);
});

test("COD eligibility guard rejects carts above ₹1000", () => {
  const isCodEligible = (totalInr: number) => totalInr > 0 && totalInr <= 1000;
  assert.equal(isCodEligible(450), true);
  assert.equal(isCodEligible(1000), true);
  assert.equal(isCodEligible(1001), false);
});

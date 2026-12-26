@bdd @regression @financial @reconciliation
Feature: Reconcile balances and signed payments separately by currency

  Background:
    Given two independent customer portfolios
    And a USD portfolio with two credits and a debit
    When the bank records are migrated

  @smoke
  Scenario: Three currencies retain their exact independent totals
    When the run is reconciled
    Then the exact amounts in minor units are
      | currency | balance | credits | debits | net  | payments |
      | PLN      | 10005   | 1250    | 0      | 1250 | 1        |
      | EUR      | -100    | 0       | -325   | -325 | 1        |
      | USD      | 250     | 300     | -100   | 200  | 3        |

  @negative
  Scenario Outline: A single minor unit matters for <record>
    When <record> increases by one minor unit
    And the run is reconciled
    Then the <metric> discrepancy for <record> is one PLN minor unit

    Examples:
      | record | metric        |
      | T1     | amount_minor  |
      | A1     | balance_minor |

  @negative
  Scenario: Offsetting errors do not hide incorrect payments
    When two USD credits are offset by opposite minor units
    And the run is reconciled
    Then USD financial totals agree but both credit amounts fail comparison

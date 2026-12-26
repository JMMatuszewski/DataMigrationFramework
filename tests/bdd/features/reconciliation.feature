@bdd @regression @reconciliation
Feature: Detect differences independently of migration statistics

  Background:
    Given two independent customer portfolios

  @smoke
  Scenario: A correct migration reconciles every eligible row
    When the bank records are migrated
    And the run is reconciled
    Then all 6 eligible records match without discrepancies

  @negative
  Scenario Outline: Identify a <change> in the destination
    When the bank records are migrated
    And the destination has a <change>
    And the run is reconciled
    Then the missing and unexpected payments are <missing> and <extra>

    Examples:
      | change                | missing | extra |
      | missing payment       | T1      | none  |
      | new payment           | none    | T9    |
      | replaced payment      | T1      | T9    |

  @negative
  Scenario: A changed phone is detected without disclosure
    When the bank records are migrated
    And the destination has a changed phone
    And the run is reconciled
    Then the C1 phone mismatch is redacted

  @negative
  Scenario: Incorrect recorded customer totals are detected
    When the bank records are migrated
    And the audit claims four customer inserts
    And the run is reconciled
    Then the customer accounting discrepancy shows 2 expected and 4 recorded

  @negative
  Scenario Outline: Detect <defect> evidence for a rejected payment
    Given the first account reference is "A9"
    When the bank records are migrated
    And the payment rejection evidence is <defect>
    And the run is reconciled
    Then rejection verification fails for T1 with expected reason orphan

    Examples:
      | defect    |
      | missing   |
      | incorrect |

  @negative
  Scenario Outline: Historical comparison requires the original <input>
    When the bank records are migrated
    And the <input> changes after migration
    And the run is reconciled
    Then the <input> fingerprint and historical comparison remain unverified

    Examples:
      | input   |
      | source  |
      | mapping |

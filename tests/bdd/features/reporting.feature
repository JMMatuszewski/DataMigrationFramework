@bdd @regression @reporting @reconciliation
Feature: Retain audit evidence for data quality decisions

  Scenario: A correctly rejected payment reconciles and remains in history
    Given two independent customer portfolios
    And the first account reference is "A9"
    When the bank records are migrated
    Then the run records 5 inserts, 0 skips, 1 rejection and 0 conflicts
    And the issues for the first portfolio are orphan
    When the run is reconciled
    Then all 5 eligible records match without discrepancies
    When the reconciliation is saved and exported
    Then the stored and exported evidence agrees for the selected run
    And the exact historical target snapshot remains unverified

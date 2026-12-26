@bdd @regression @idempotency
Feature: Safe repeat migration

  @smoke
  Scenario: Replaying an unchanged file retains values and both audit entries
    Given two independent customer portfolios
    When the bank records are migrated
    Then the run records 6 inserts, 0 skips, 0 rejections and 0 conflicts
    When the same records are migrated again
    Then the run records 0 inserts, 6 skips, 0 rejections and 0 conflicts
    And the original business values and both run entries are intact

@bdd @regression @migration
Feature: Transfer of banking records

  @smoke @integrity @transactional
  Scenario: Two customers retain their accounts and payments
    Given two independent customer portfolios
    When the bank records are migrated
    Then the committed relationships are
      | customer | account | transaction | currency | amount |
      | C1       | A1      | T1          | PLN      | 1250   |
      | C2       | A2      | T2          | EUR      | -325   |
    And the run records 6 inserts, 0 skips, 0 rejections and 0 conflicts

  @smoke
  Scenario: An empty source completes without inventing records
    Given an empty source
    When the bank records are migrated
    Then the target has no business records
    And the run records 0 inserts, 0 skips, 0 rejections and 0 conflicts

  @data_quality
  Scenario: Formatting differences preserve business meaning
    Given two independent customer portfolios
    And the first portfolio has irregular spacing and letter case
    When the bank records are migrated
    Then the first portfolio has the agreed canonical values
    And the run records 6 inserts, 0 skips, 0 rejections and 0 conflicts

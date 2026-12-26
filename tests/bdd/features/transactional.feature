@bdd @regression @transactional @negative
Feature: Atomic settlement of a migration

  Scenario: A payment load failure leaves no partial business records
    Given two independent customer portfolios
    And the database will fail while accepting payments
    When the bank records are migrated
    Then the target has no business records
    But the failed run remains with zero committed inserts

@bdd @regression @conflict @negative
Feature: Protect existing target data

  Background:
    Given two independent customer portfolios

  Scenario: A competing customer identity blocks the incoming family
    Given the target already has C1 with a different surname
    When the bank records are migrated
    Then the run records 3 inserts, 0 skips, 2 rejections and 1 conflict
    And the original C1 surname remains and its incoming dependents are blocked

  Scenario: An account number cannot be reassigned to another identifier
    Given the target already assigns number DEMO1 to account A9
    When the bank records are migrated
    Then the run records 3 inserts, 1 skip, 1 rejection and 1 conflict
    And A9 keeps number DEMO1 and the incoming payment is blocked

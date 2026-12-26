@bdd @regression @data_quality
Feature: Reject invalid records while retaining unrelated business

  Background:
    Given two independent customer portfolios

  @negative
  Scenario Outline: Reject an invalid <attribute> without losing another customer
    Given the first <attribute> is "<value>"
    When the bank records are migrated
    Then the issues for the first portfolio are <issues>
    And the second portfolio remains complete and the first retains <survivors>

    Examples:
      | attribute       | value                 | issues                                       | survivors |
      | name            | missing               | required,blocked_parent,blocked_parent        | none      |
      | email           | malformed             | invalid_email,blocked_parent,blocked_parent   | none      |
      | birth date      | 31/02/1990            | invalid_date,blocked_parent,blocked_parent    | none      |
      | customer status | X                     | invalid_customer_status,blocked_parent,blocked_parent | none |
      | currency        | BTC                   | invalid_currency,blocked_parent              | customer  |
      | balance         | broken                | invalid_money,blocked_parent                 | customer  |
      | balance         | 1.001                 | invalid_money,blocked_parent                 | customer  |
      | balance         | 1e5                   | invalid_money,blocked_parent                 | customer  |
      | balance         | 92233720368547758.08  | money_range,blocked_parent                   | customer  |
      | balance         | -92233720368547758.09 | money_range,blocked_parent                   | customer  |

  @negative
  Scenario: All members of a duplicate customer group are rejected
    Given a second source row claims customer C1
    When the bank records are migrated
    Then both C1 rows have duplicate evidence and their dependents are blocked
    And the second portfolio remains complete and the first retains none

  @financial
  Scenario Outline: Store a balance of <value> exactly
    Given the first balance is "<value>"
    When the bank records are migrated
    Then account A1 holds <minor> minor units
    And the run records 6 inserts, 0 skips, 0 rejections and 0 conflicts

    Examples:
      | value                 | minor                |
      | 0.00                  | 0                    |
      | 12.3                  | 1230                 |
      | 0.01                  | 1                    |
      | 92233720368547758.07  | 9223372036854775807  |
      | -92233720368547758.08 | -9223372036854775808 |

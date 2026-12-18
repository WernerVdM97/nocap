# shellcheck shell=bash disable=SC2154
# What the traffic cost, shown only when it is billed per request (see nc_billing). On a
# subscription the spend is already answered by the two window gauges, and a price there would
# be a number with nothing to do about it. No glyph: "$" is the glyph. Client-side at list
# price, so it is an estimate and not the invoice.
seg_cost() {
  nc_billing
  [ -n "$nc_on_demand" ] && [ -n "$nc_cost" ] || return 0
  [ "$nc_f_cost" != "0.00" ] && tile 60 right yellow "" "\$${nc_f_cost}" bold
  return 0
}

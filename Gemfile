source "https://rubygems.org"

gem "jekyll", "~> 4.3"
gem "jekyll-seo-tag"
gem "jekyll-sitemap"
gem "jekyll-feed"
gem "kramdown"
gem "rouge"

# W105 (2026-12-15): CF Pages build failed 5 days straight (2026-12-10 → 12-15)
# with `cannot load such file -- bigdecimal (LoadError)`.
# Cause: CF Pages build image moved to Ruby 3.4.x, where `bigdecimal` is NO
# LONGER a default gem (Ruby 3.4 removed it from the default gem set), but
# liquid 4.x does `require "bigdecimal"` in standardfilters.rb.
# Without an explicit dependency, bundler does not install bigdecimal
# (resolution drift: the 2026-12-09 build happened to pull it in transitively,
# the 2026-12-10 build did not) -> every subsequent build dies at `jekyll build`.
# Declaring it explicitly makes the dependency deterministic.
gem "bigdecimal"

# Minima theme — we override but still need it as base
gem "minima", "~> 2.5"

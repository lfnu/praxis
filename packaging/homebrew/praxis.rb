# Homebrew cask template, filled at release: the Release workflow sets `version`
# and `sha256` (the SHA-256 of Praxis-macOS.dmg as listed in SHA256SUMS) and
# attaches the filled praxis.rb to the release. The zero placeholder below
# never matches a real download, so an unfilled cask fails closed.
cask "praxis" do
  version "0.0.0"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"

  url "https://github.com/lfnu/praxis/releases/download/v#{version}/Praxis-macOS.dmg",
      verified: "github.com/lfnu/praxis/"
  name "Praxis"
  desc "Open-source voice and screen agent that clicks and types in your apps"
  homepage "https://github.com/lfnu/praxis"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: ">= :sonoma"

  app "Praxis.app"

  zap trash: [
    "~/.config/praxis",
    "~/.praxis",
    "~/Library/Application Support/Praxis",
    "~/Library/Logs/Praxis",
    "~/Library/Preferences/org.lfnu.praxis.app.plist",
  ]

  caveats <<~EOS
    Praxis is not notarized yet. The first time you open it, macOS blocks it:
    open System Settings > Privacy & Security and click Open Anyway.
  EOS
end

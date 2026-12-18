# Homebrew cask template, filled at release: the Release workflow sets `version`
# and `sha256` (the SHA-256 of Glide-macOS.dmg as listed in SHA256SUMS) and
# attaches the filled glide.rb to the release. The zero placeholder below
# never matches a real download, so an unfilled cask fails closed.
cask "glide" do
  version "0.0.0"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"

  url "https://github.com/mapleaiorg/glide/releases/download/v#{version}/Glide-macOS.dmg",
      verified: "github.com/mapleaiorg/glide/"
  name "Glide"
  desc "Open-source voice and screen agent that clicks and types in your apps"
  homepage "https://mapleaiorg.github.io/glide//"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: ">= :sonoma"

  app "Glide.app"

  zap trash: [
    "~/.config/glide",
    "~/.glide",
    "~/Library/Application Support/Glide",
    "~/Library/Logs/Glide",
    "~/Library/Preferences/org.mapleai.glide.app.plist",
  ]

  caveats <<~EOS
    Glide is not notarized yet. The first time you open it, macOS blocks it:
    open System Settings > Privacy & Security and click Open Anyway.
  EOS
end

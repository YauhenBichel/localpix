class Localpix < Formula
  include Language::Python::Virtualenv

  desc "Read, check and cover private values in pictures and PDFs, on your own machine"
  homepage "https://github.com/YauhenBichel/localpix"
  # Pinned to a commit of main until the first release is on PyPI; then switch url and sha256 to the sdist.
  url "https://github.com/YauhenBichel/localpix/archive/10dfd15ef88f6942340aa0271e75523574a13438.tar.gz"
  version "0.1.0"
  sha256 "6917bf32efe17832360730973f79e421899b30f1cdca1b9a86f39fd6028d785c"
  license "MIT"
  head "https://github.com/YauhenBichel/localpix.git", branch: "main"

  depends_on "pillow"
  depends_on "python@3.14"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match "picture_reader", shell_output("#{bin}/localpix doctor")
    assert_match "picture_report", shell_output("#{bin}/localpix tools mcp")
  end
end

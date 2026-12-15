class Localpix < Formula
  include Language::Python::Virtualenv

  desc "Read, check and cover private values in pictures and PDFs, on-device"
  homepage "https://github.com/YauhenBichel/localpix"
  url "FILL-IN: the sdist URL from https://pypi.org/project/localpix/#files"
  sha256 "FILL-IN"
  license "MIT"

  depends_on "pillow"
  depends_on "python@3.12"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match "picture_reader", shell_output("#{bin}/localpix doctor")
  end
end

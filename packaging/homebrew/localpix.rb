class Localpix < Formula
  include Language::Python::Virtualenv

  desc "Read, check and cover private values in pictures and PDFs, on your own machine"
  homepage "https://github.com/YauhenBichel/localpix"
  url "https://files.pythonhosted.org/packages/0b/7b/a0a2f6f446deecefe9336f45dd347810f307a7262fcd093e8b32cacb8acb/localpix-0.1.0.tar.gz"
  sha256 "569a853a17fddfffa3ed7ba09a503a8e8aa620a9628307eec87f29ab2fc8b634"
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

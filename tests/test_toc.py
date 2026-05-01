from web2epub.toc import group_by_volume, parse_toc


def test_parse_toc_understands_wayback_wrapped_structured_toc() -> None:
    html = """
    <html>
      <body>
        <div id="table-of-contents">
          <div class="volume-wrapper">
            <h2 class="volume-title">Volume 2</h2>
            <div class="chapter-entry">
              <a href="https://web.archive.org/web/20260307154734/https://wanderinginn.com/2017/03/12/2-01/">
                2.00
              </a>
            </div>
            <div class="chapter-entry">
              <a href="https://web.archive.org/web/20260307154734/https://wanderinginn.com/2017/03/15/2-02/">
                2.01
              </a>
            </div>
            <div class="chapter-entry">
              <a href="https://web.archive.org/web/20260307154734/https://wanderinginn.com/book/fae-and-fare/">
                Book 2
              </a>
            </div>
          </div>
        </div>
      </body>
    </html>
    """

    chapters = parse_toc(html)

    assert [chapter.title for chapter in chapters] == ["2.00", "2.01"]
    assert all(chapter.volume == "Volume 2" for chapter in chapters)

    grouped = group_by_volume(chapters)
    assert list(grouped) == ["Volume 2"]

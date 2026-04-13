from career_agent.utils.file_parser import ResumeParserError, parse_resume


def test_parse_txt_resume():
    content = b"Python Developer\nSkills: Python, SQL"
    parsed = parse_resume("resume.txt", content)
    assert "Python Developer" in parsed


def test_unsupported_file_format():
    try:
        parse_resume("resume.png", b"binary")
        assert False, "Expected ResumeParserError"
    except ResumeParserError:
        assert True

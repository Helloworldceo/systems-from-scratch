import pytest

from template_engine import Template, TemplateError


def test_simple_variable_substitution():
    t = Template("Hello, {{ name }}!")
    assert t.render({"name": "World"}) == "Hello, World!"
    assert t.render({"name": None}) == "Hello, !"
    assert t.render({}) == "Hello, !"


def test_dotted_lookup():
    t = Template("{{ user.name }} is {{ user.age }} years old")
    assert t.render({"user": {"name": "Ada", "age": 36}}) == "Ada is 36 years old"


def test_if_else():
    t = Template("{% if logged_in %}Welcome back{% else %}Please log in{% endif %}")
    assert t.render({"logged_in": True}) == "Welcome back"
    assert t.render({"logged_in": False}) == "Please log in"
    assert t.render({}) == "Please log in"


def test_for_loop():
    t = Template("{% for item in items %}{{ item }}{% endfor %}")
    assert t.render({"items": ["a", "b", "c"]}) == "abc"
    assert t.render({"items": []}) == ""


def test_for_with_index_and_nested_if():
    src = "{% for i, name in people %}{% if i > 0 %}, {% endif %}{{ name }}{% endfor %}"
    t = Template(src)
    assert t.render({"people": ["Ada", "Grace", "Lin"]}) == "Ada, Grace, Lin"


def test_comparison_and_literals():
    t = Template("{% if score >= 90 %}A{% else %}B{% endif %}")
    assert t.render({"score": 95}) == "A"
    assert t.render({"score": 80}) == "B"


def test_unclosed_block_raises():
    with pytest.raises(TemplateError):
        Template("{% if true %}oops")


def test_bad_for_header_raises():
    t = Template("{% for bad syntax %}x{% endfor %}")
    with pytest.raises(TemplateError):
        t.render({"items": [1]})

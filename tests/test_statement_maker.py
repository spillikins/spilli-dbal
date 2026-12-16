from typing import Any

import pytest
from spilli_dbal.statement_maker import StatementMaker
from sqlalchemy import Select
from sqlalchemy import select

from tests.constants import UNIQUE_STRING


@pytest.fixture
def fx_make_stmt():
    def _create_item(
        model,
        where: dict[str, list[Any]] = None,
        order_by: list[dict[str, list[Any]]] = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> Select:
        params = {}

        if limit is not None:
            params['limit'] = limit

        if offset is not None:
            params['offset'] = offset

        if where:
            params['where'] = where

        if order_by:
            params['order_by'] = order_by

        return StatementMaker(model, **params).make_stmt()

    return _create_item


def test_statement_maker__init(fx_table_models):
    Parents, _, _ = fx_table_models

    stmt = StatementMaker(Parents, limit=0, offset=1).make_stmt()
    assert stmt.compile().string == select(Parents).limit(0).offset(1).compile().string


def test_statement_maker__stmt_none(fx_table_models):
    Parents, _, _ = fx_table_models

    stmt = StatementMaker(Parents, stmt=None, limit=0, offset=1).make_stmt()
    assert stmt.compile().string == select(Parents).limit(0).offset(1).compile().string


def test_statement_maker__uses_provided_stmt(fx_table_models):
    Parents, _, _ = fx_table_models

    base_stmt = select(Parents).where(Parents.first == 'x')
    stmt = StatementMaker(
        Parents,
        where={'and': [{'col': 'second', 'opr': 'eq', 'value': 'y'}]},
        order_by=[{'col': 'id', 'opr': 'asc'}],
        limit=10,
        offset=5,
        stmt=base_stmt,
    ).make_stmt()

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.first == 'x')
        .where(Parents.second == 'y')
        .order_by(Parents.id.asc())
        .limit(10)
        .offset(5)
        .compile()
        .string
    )

    assert stmt.compile().string == compiled_control_stmt


def test_statement_maker__stmt_wrong_model(fx_table_models):
    Parents, Children, _ = fx_table_models

    with pytest.raises(
        ValueError,
        match='Statement first entity must match the StatementMaker model <Parents>.',
    ):
        StatementMaker(Parents, stmt=select(Children))


def test_statement_maker__uses_provided_stmt_with_join_and_filter(fx_table_models):
    Parents, Children, _ = fx_table_models

    base_stmt = (
        select(Parents)
        .join(Children, Children.parent_id == Parents.id)
        .where(Children.first == 'child-name')
    )

    where = {'and': [{'col': 'first', 'opr': 'eq', 'value': 'parent-name'}]}
    stmt = StatementMaker(Parents, where=where, limit=10, offset=0, stmt=base_stmt).make_stmt()

    compiled_control_stmt = (
        select(Parents)
        .join(Children, Children.parent_id == Parents.id)
        .where(Children.first == 'child-name')
        .where(Parents.first == 'parent-name')
        .limit(10)
        .offset(0)
        .compile()
        .string
    )

    assert stmt.compile().string == compiled_control_stmt


def test_statement_maker__filter__lt(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'created_at', 'opr': 'lt', 'value': parent_1.created_at}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.created_at < parent_1.created_at)
        .limit(0)
        .offset(1)
        .compile()
        .string
    )

    assert compiled_stmt == compiled_control_stmt


def test_statement_maker__filter__le(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'created_at', 'opr': 'le', 'value': parent_1.created_at}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.created_at <= parent_1.created_at)
        .limit(0)
        .offset(1)
        .compile()
        .string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter__eq(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'id', 'opr': 'eq', 'value': parent_1.id}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents).where(Parents.id == parent_1.id).limit(0).offset(1).compile().string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter__ne(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'id', 'opr': 'ne', 'value': parent_1.id}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents).where(Parents.id != parent_1.id).limit(0).offset(1).compile().string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter__ge(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'created_at', 'opr': 'ge', 'value': parent_1.created_at}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.created_at >= parent_1.created_at)
        .limit(0)
        .offset(1)
        .compile()
        .string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter__gt(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'created_at', 'opr': 'gt', 'value': parent_1.created_at}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.created_at > parent_1.created_at)
        .limit(0)
        .offset(1)
        .compile()
        .string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter_in(fx_table_models, fx_make_stmt, fx_parent__create, fx_session):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'id', 'opr': 'in', 'value': [parent_1.id]}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents).where(Parents.id.in_([parent_1.id])).limit(0).offset(1).compile().string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter_contains(
    fx_table_models, fx_make_stmt, fx_parent__create, fx_session
):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={'and': [{'col': 'id', 'opr': 'ilike', 'value': parent_1.first[:4]}]},
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.id.ilike(f'%{parent_1.first[:4]}%'))
        .limit(0)
        .offset(1)
        .compile()
        .string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__filter__le_ge(
    fx_table_models, fx_make_stmt, fx_parent__create, fx_session
):
    Parents, _, _ = fx_table_models

    parent_1 = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})

    statement_maker = fx_make_stmt(
        Parents,
        where={
            'and': [
                {'col': 'created_at', 'opr': 'le', 'value': parent_1.created_at},
                {'col': 'created_at', 'opr': 'ge', 'value': parent_1.created_at},
            ]
        },
    )
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents)
        .where(Parents.created_at <= parent_1.created_at, Parents.created_at >= parent_1.id)
        .limit(0)
        .offset(1)
        .compile()
        .string
    )

    assert compiled_stmt in compiled_control_stmt


def test_statement_maker__sort(fx_table_models, fx_make_stmt):
    Parents, _, _ = fx_table_models

    statement_maker = fx_make_stmt(Parents, order_by=[{'col': 'id', 'opr': 'asc'}])
    compiled_stmt = statement_maker.compile().string

    compiled_control_stmt = (
        select(Parents).order_by(Parents.id.asc()).limit(0).offset(1).compile().string
    )

    assert compiled_stmt in compiled_control_stmt

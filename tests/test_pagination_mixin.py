from datetime import timezone
from math import ceil
from typing import Any
from uuid import UUID

import pytest
from spilli_dbal import AsyncSqlaDBAL
from spilli_dbal.dbal.exceptions import DBALPaginateException
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.constants import UNIQUE_STRING
from tests.contrib.schemas import ParentPaginationSchema


@pytest.fixture
def fx_parent__paginate(fx_parent_dbal):
    def _f(session: Session, data: dict[str, Any]):
        params = {k: v for k, v in data.items() if k not in ['fields']}

        result = fx_parent_dbal(session).paginate(**params)

        only = data.get('fields')

        return ParentPaginationSchema(only=only).dump(result)

    return _f


@pytest.fixture
def fx_parent__update(fx_parent_dbal):
    def _f(session: Session, data: dict[str, Any]):
        return fx_parent_dbal(session).update(**data)

    return _f


@pytest.fixture
def fx_parents__bulk(fx_parent__create):
    def _f(session: Session, count: int) -> list[Any]:
        return [fx_parent__create(session, {'first': next(UNIQUE_STRING)}) for _ in range(count)]

    return _f


def test_pagination__pagination(fx_session, fx_parents__bulk, fx_parent__paginate):
    ids = [parent.id for parent in fx_parents__bulk(fx_session, 3)]

    data = {'page': 1, 'per_page': 2, 'ids': ids, 'fields': ['items.id', 'items.first']}
    items = fx_parent__paginate(fx_session, data)

    assert items['items']
    assert len(items['items']) == 2
    for item in items['items']:
        assert UUID(item['id'])
        assert isinstance(item['first'], str)

    data = {'page': 2, 'per_page': 2, 'ids': ids, 'fields': ['items.id', 'items.first']}
    items = fx_parent__paginate(fx_session, data)

    assert items['items']
    assert len(items['items']) == 1
    for item in items['items']:
        assert UUID(item['id'])
        assert isinstance(item['first'], str)


def test_pagination__sorting(fx_session, fx_parents__bulk, fx_parent__paginate):
    ids = [parent.id for parent in fx_parents__bulk(fx_session, 3)]

    data = {'ids': ids, 'sort__created_at': 'asc'}
    items_asc = fx_parent__paginate(fx_session, data)
    asc_ids = [item['id'] for item in items_asc['items']]

    data = {'ids': ids, 'sort__created_at': 'desc'}
    items_desc = fx_parent__paginate(fx_session, data)
    desc_ids = [item['id'] for item in items_desc['items']]

    assert asc_ids[0] == desc_ids[-1]


def test_pagination__searching(fx_session, fx_parents__bulk, fx_parent__paginate):
    new_item, _ = fx_parents__bulk(fx_session, 2)
    search_substring = new_item.first[3:]

    data = {'fields': ['items.id', 'items.first'], 'contain__first': search_substring}
    items = fx_parent__paginate(fx_session, data)
    for item in items['items']:
        assert search_substring in item['first']


def test_pagination__get_fields_of_list(fx_session, fx_parents__bulk, fx_parent__paginate):
    fx_parents__bulk(fx_session, 1)

    data = {'fields': ['items.id', 'items.first']}
    items = fx_parent__paginate(fx_session, data)

    assert list(items['items'][0]) == ['id', 'first']


def test_pagination__filtrating(
    fx_session, fx_parent__create, fx_parents__bulk, fx_parent__update, fx_parent__paginate
):
    first_item = fx_parent__create(fx_session, {'first': next(UNIQUE_STRING)})
    fx_parents__bulk(fx_session, 10)

    patched_item_payload = {'id': first_item.id, 'first': 'first for test filtrating'}
    patched_first_item = fx_parent__update(fx_session, patched_item_payload)

    data = {'eq__first': patched_first_item.first}
    items = fx_parent__paginate(fx_session, data)

    assert len(items['items']) == 1
    assert items['items'][0]['id'] == str(first_item.id)


@pytest.mark.parametrize('sort', ['asc', 'desc'])
def test_pagination__interval_filtration(fx_session, fx_parents__bulk, fx_parent__paginate, sort):
    item_1, item_2, item_3 = fx_parents__bulk(fx_session, 3)

    data = {
        'ids': [item_1.id, item_2.id, item_3.id],
        'sort__created_at': sort,
        'ge__created_at': item_1.created_at.replace(tzinfo=timezone.utc),
        'le__created_at': item_2.created_at.replace(tzinfo=timezone.utc),
    }
    items_asc = fx_parent__paginate(fx_session, data)

    assert items_asc['items']
    assert len(items_asc['items']) == 2

    item_ids = [item['id'] for item in items_asc['items']]
    db_ids = [str(item_1.id), str(item_2.id)]

    if sort == 'asc':
        assert item_ids == db_ids
    else:
        assert item_ids == db_ids[::-1]


@pytest.mark.parametrize('page', [-1])
@pytest.mark.parametrize('per_page', [-1, 0])
def test_pagination__get_non_exist_page(
    fx_session, fx_parents__bulk, fx_parent__paginate, page, per_page
):
    fx_parents__bulk(fx_session, 1)

    data = {'page': page, 'per_page': per_page, 'include_metadata': 'enable'}
    with pytest.raises(DBALPaginateException):
        fx_parent__paginate(fx_session, data)


@pytest.mark.parametrize('page', [1, 2])
@pytest.mark.parametrize('per_page', [1, 2])
def test_pagination__get_pages(fx_session, fx_parents__bulk, fx_parent__paginate, page, per_page):
    fx_parents__bulk(fx_session, 4)

    data = {'page': page, 'per_page': per_page, 'include_metadata': 'enable'}
    items = fx_parent__paginate(fx_session, data)

    assert items['_metadata']['pagination']['page'] == page
    assert items['_metadata']['pagination']['per_page'] == per_page
    assert items['_metadata']['pagination']['pages'] == ceil(
        items['_metadata']['pagination']['total'] / per_page
    )
    assert items['_metadata']['pagination']['total'] > 1
    assert len(items['items']) == per_page


def test_pagination__count_pages_total(fx_session, fx_parents__bulk, fx_parent__paginate):
    item_1, _ = fx_parents__bulk(fx_session, 2)

    data = {'eq__id': item_1.id, 'include_metadata': 'enable'}
    items = fx_parent__paginate(fx_session, data)

    assert items['_metadata']['pagination']['pages'] == 1
    assert items['_metadata']['pagination']['total'] == 1
    assert len(items['items']) == 1


def test_pagination__without_meta_pagination(fx_session, fx_parents__bulk, fx_parent__paginate):
    fx_parents__bulk(fx_session, 2)

    data = {'page': 1, 'per_page': 2}
    items = fx_parent__paginate(fx_session, data)

    assert '_metadata' not in items
    assert items['items']


def test_pagination__fields_for_relations(
    fx_session,
    fx_parent__create,
    fx_child__create,
    fx_father__create,
    fx_parent__paginate,
):
    new_father_1 = fx_father__create(fx_session, {'first': next(UNIQUE_STRING)})
    new_parent_1 = fx_parent__create(
        fx_session, {'first': next(UNIQUE_STRING), 'father_id': new_father_1.id}
    )
    fx_child__create(fx_session, {'first': next(UNIQUE_STRING), 'parent_id': new_parent_1.id})

    new_father = fx_father__create(fx_session, {'first': next(UNIQUE_STRING)})
    new_parent = fx_parent__create(
        fx_session, {'first': next(UNIQUE_STRING), 'father_id': new_father.id}
    )
    new_child = fx_child__create(
        fx_session, {'first': next(UNIQUE_STRING), 'parent_id': new_parent.id}
    )

    data = {
        'fields': [
            'items.id',
            'items.second',
            'items.created_at',
            'items.father.id',
            'items.father.created_at',
            'items.children.id',
            'items.children.parent_id',
        ],
        'eq__id': new_parent.id,
    }
    items = fx_parent__paginate(fx_session, data)

    assert len(items['items']) == 1
    assert items['items'][0]['id'] == str(new_parent.id)
    assert items['items'][0].get('second') is None
    assert items['items'][0]['created_at'] == new_parent.created_at.isoformat()
    assert items['items'][0]['father'] == {
        'id': str(new_father.id),
        'created_at': new_father.created_at.isoformat(),
    }
    assert items['items'][0]['children'] == [
        {'id': str(new_child.id), 'parent_id': str(new_parent.id)}
    ]


def test_pagination__pagination__nullable(fx_session, fx_parents__bulk, fx_parent__paginate):
    fx_parents__bulk(fx_session, 3)

    data = {'page': 0, 'per_page': 0, 'include_metadata': 'enable'}

    with pytest.raises(DBALPaginateException) as exc:
        fx_parent__paginate(fx_session, data)

    assert exc.value.args[0] == 'Page <0> must be greater <1>.'


def test_pagination__format_param_error(fx_session, fx_parents__bulk, fx_parent__paginate):
    item_1, _ = fx_parents__bulk(fx_session, 2)

    data = {'eq_id': item_1.id}

    with pytest.raises(DBALPaginateException) as exc:
        fx_parent__paginate(fx_session, data)

    assert exc.value.args[0] == 'not enough values to unpack (expected 2, got 1)'


def test_pagination__paginate_with_join_and_filter_stmt(
    fx_session, fx_table_models, fx_parent__create, fx_child__create, fx_parent_dbal
):
    Parents, Children, _ = fx_table_models

    parent_first = next(UNIQUE_STRING)
    other_parent_first = next(UNIQUE_STRING)
    child_first = next(UNIQUE_STRING)
    other_child_first = next(UNIQUE_STRING)

    parent_match = fx_parent__create(fx_session, {'first': parent_first})
    parent_other = fx_parent__create(fx_session, {'first': other_parent_first})
    fx_child__create(fx_session, {'first': child_first, 'parent_id': parent_match.id})
    fx_child__create(fx_session, {'first': other_child_first, 'parent_id': parent_other.id})

    base_stmt = (
        select(Parents)
        .join(Children, Children.parent_id == Parents.id)
        .where(Children.first == child_first)
    )

    result = fx_parent_dbal(fx_session).paginate(
        page=1,
        per_page=20,
        include_metadata=True,
        stmt=base_stmt,
        eq__first=parent_first,
    )

    assert [item.id for item in result['items']] == [parent_match.id]
    assert result['_metadata']['pagination'] == {
        'page': 1,
        'per_page': 20,
        'pages': 1,
        'total': 1,
    }


@pytest.mark.asyncio
async def test_pagination__paginate_with_join_and_filter_stmt_async(
    fx_async_session, fx_table_models, fx_async_parent_dbal
):
    Parents, Children, _ = fx_table_models

    class AsyncChildDBAL(AsyncSqlaDBAL[Children]):
        """DBAL for Children."""

    parent_first = next(UNIQUE_STRING)
    other_parent_first = next(UNIQUE_STRING)
    child_first = next(UNIQUE_STRING)
    other_child_first = next(UNIQUE_STRING)

    parent_match = await fx_async_parent_dbal(fx_async_session).create(first=parent_first)
    parent_other = await fx_async_parent_dbal(fx_async_session).create(first=other_parent_first)
    await AsyncChildDBAL(fx_async_session).create(first=child_first, parent_id=parent_match.id)
    await AsyncChildDBAL(fx_async_session).create(
        first=other_child_first, parent_id=parent_other.id
    )

    base_stmt = (
        select(Parents)
        .join(Children, Children.parent_id == Parents.id)
        .where(Children.first == child_first)
    )

    result = await fx_async_parent_dbal(fx_async_session).paginate(
        page=1,
        per_page=20,
        include_metadata=True,
        stmt=base_stmt,
        eq__first=parent_first,
    )

    assert [item.id for item in result['items']] == [parent_match.id]
    assert result['_metadata']['pagination'] == {
        'page': 1,
        'per_page': 20,
        'pages': 1,
        'total': 1,
    }

from app.market_data.deduplication import StreamDeduplicator


def test_stream_deduplicator_rejects_replayed_trade_events():
    deduplicator = StreamDeduplicator()

    assert deduplicator.should_accept_trade("BTCUSDT", 1001) is True
    assert deduplicator.should_accept_trade("BTCUSDT", 1001) is False
    assert deduplicator.should_accept_trade("BTCUSDT", 1000) is False
    assert deduplicator.should_accept_trade("BTCUSDT", 1002) is True


def test_stream_deduplicator_rejects_replayed_order_book_updates():
    deduplicator = StreamDeduplicator()

    assert deduplicator.should_accept_order_book("BTCUSDT", 10) is True
    assert deduplicator.should_accept_order_book("BTCUSDT", 10) is False
    assert deduplicator.should_accept_order_book("BTCUSDT", 9) is False
    assert deduplicator.should_accept_order_book("BTCUSDT", 11) is True

package com.techmarket.common.api;

import java.util.List;

public record CursorResponse<T>(List<T> items, String nextCursor) {
}

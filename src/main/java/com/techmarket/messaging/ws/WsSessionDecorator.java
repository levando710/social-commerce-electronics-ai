package com.techmarket.messaging.ws;

import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.WebSocketHandler;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.WebSocketHandlerDecorator;
import org.springframework.web.socket.handler.WebSocketHandlerDecoratorFactory;

/** Ghi nhận WebSocketSession vào registry để server có thể chủ động đóng phiên. */
@Component
public class WsSessionDecorator implements WebSocketHandlerDecoratorFactory {

    private final WsSessionRegistry registry;

    public WsSessionDecorator(WsSessionRegistry registry) {
        this.registry = registry;
    }

    @Override
    public WebSocketHandler decorate(WebSocketHandler handler) {
        return new WebSocketHandlerDecorator(handler) {
            @Override
            public void afterConnectionEstablished(WebSocketSession session) throws Exception {
                registry.opened(session);
                super.afterConnectionEstablished(session);
            }

            @Override
            public void afterConnectionClosed(WebSocketSession session, CloseStatus closeStatus) throws Exception {
                registry.closed(session);
                super.afterConnectionClosed(session, closeStatus);
            }
        };
    }
}

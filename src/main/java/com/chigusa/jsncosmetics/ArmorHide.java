package com.chigusa.jsncosmetics;

import io.netty.buffer.ByteBuf;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 防具を見えなくする（部位ごと）。強さはそのまま、見た目だけ。
 * 印のビット：1 足、2 脚、4 胴、8 頭。サーバーに覚えておいて、みんなに知らせる（ほかの人からも見えなくなる）。
 */
@EventBusSubscriber(modid = JsnCosmetics.MODID)
public final class ArmorHide {
    private static final String KEY = "jsn_cos_armor_hide";
    /** プレイヤー → 印（サーバーとクライアントの両方で使う） */
    public static final Map<UUID, Integer> MASK = new ConcurrentHashMap<>();

    public static int mask(UUID id) {
        return MASK.getOrDefault(id, 0);
    }

    /** 自分 → サーバー：この印にしたい。サーバー → みんな：この人の印 */
    public record Payload(UUID player, int mask) implements CustomPacketPayload {
        public static final Type<Payload> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(JsnCosmetics.MODID, "armor_hide"));
        public static final StreamCodec<ByteBuf, Payload> STREAM_CODEC = StreamCodec.composite(
                UUIDUtil.STREAM_CODEC, Payload::player, ByteBufCodecs.VAR_INT, Payload::mask, Payload::new);

        @Override
        public Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    @EventBusSubscriber(modid = JsnCosmetics.MODID, bus = EventBusSubscriber.Bus.MOD)
    public static final class Net {
        @SubscribeEvent
        public static void register(RegisterPayloadHandlersEvent event) {
            event.registrar("1").optional().playBidirectional(Payload.TYPE, Payload.STREAM_CODEC, (p, ctx) -> ctx.enqueueWork(() -> {
                if (ctx.player() instanceof ServerPlayer sp) {
                    int m = p.mask() & 15;
                    sp.getPersistentData().putInt(KEY, m);
                    MASK.put(sp.getUUID(), m);
                    PacketDistributor.sendToAllPlayers(new Payload(sp.getUUID(), m));
                } else {
                    MASK.put(p.player(), p.mask());
                }
            }));
        }
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer sp)) return;
        int m = sp.getPersistentData().getInt(KEY);
        MASK.put(sp.getUUID(), m);
        // 入ってきた人に、みんなの印を
        for (Map.Entry<UUID, Integer> e : MASK.entrySet())
            if (e.getValue() != 0) PacketDistributor.sendToPlayer(sp, new Payload(e.getKey(), e.getValue()));
        // みんなに、入ってきた人の印を
        PacketDistributor.sendToAllPlayers(new Payload(sp.getUUID(), m));
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        MASK.remove(event.getEntity().getUUID());
    }

    private ArmorHide() {}
}

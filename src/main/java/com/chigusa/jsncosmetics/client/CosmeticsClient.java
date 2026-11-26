package com.chigusa.jsncosmetics.client;

import com.chigusa.jsncosmetics.JsnCosmetics;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import top.theillusivec4.curios.api.client.CuriosRendererRegistry;

@EventBusSubscriber(modid = JsnCosmetics.MODID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class CosmeticsClient {
    /** 服：プレイヤーの体より少しだけ大きい人の形（テクスチャはスキンと同じ並び） */
    public static final ModelLayerLocation OUTFIT = new ModelLayerLocation(ResourceLocation.fromNamespaceAndPath(JsnCosmetics.MODID, "outfit"), "main");

    public static ModelResourceLocation model(String id) {
        return ModelResourceLocation.standalone(ResourceLocation.fromNamespaceAndPath(JsnCosmetics.MODID, "cosmetic/" + id));
    }

    @SubscribeEvent
    public static void layers(EntityRenderersEvent.RegisterLayerDefinitions e) {
        e.registerLayerDefinition(OUTFIT, () -> LayerDefinition.create(HumanoidModel.createMesh(new CubeDeformation(0.3f), 0f), 64, 64));
    }

    @SubscribeEvent
    public static void models(ModelEvent.RegisterAdditional e) {
        for (JsnCosmetics.Spec s : JsnCosmetics.SPECS) {
            if (s.kind().equals("model") || s.kind().startsWith("back_") && !s.kind().equals("back_wings")) e.register(model(s.id()));
            if (s.kind().equals("back_wings")) {
                e.register(model(s.id() + "_l"));
                e.register(model(s.id() + "_r"));
            }
            if (s.kind().equals("kigurumi")) {
                e.register(model(s.id() + "_hood"));
                if (s.tail()) e.register(model(s.id() + "_tail"));
            }
        }
    }

    @SubscribeEvent
    public static void setup(FMLClientSetupEvent e) {
        e.enqueueWork(() -> {
            for (JsnCosmetics.Spec s : JsnCosmetics.SPECS) {
                CuriosRendererRegistry.register(JsnCosmetics.BY_ID.get(s.id()).get(), () -> new CosmeticRenderer(s));
            }
        });
    }

    private CosmeticsClient() {}
}

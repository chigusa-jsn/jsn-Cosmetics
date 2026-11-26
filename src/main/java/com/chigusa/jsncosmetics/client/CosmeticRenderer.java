package com.chigusa.jsncosmetics.client;

import com.chigusa.jsncosmetics.JsnCosmetics;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.model.data.ModelData;
import top.theillusivec4.curios.api.SlotContext;
import top.theillusivec4.curios.api.client.ICurioRenderer;

/**
 * 衣装を体にくっつけて描く。
 * ・耳・帽子・お面：頭の動きについていく
 * ・しっぽ：腰についていき、ゆらゆらゆれる
 * ・服：体全体にかぶせる（スキンと同じ並びのテクスチャ）
 */
public class CosmeticRenderer implements ICurioRenderer {
    private final JsnCosmetics.Spec spec;
    private HumanoidModel<LivingEntity> outfit;

    public CosmeticRenderer(JsnCosmetics.Spec spec) {
        this.spec = spec;
    }

    @Override
    @SuppressWarnings({"unchecked", "rawtypes"})
    public <T extends LivingEntity, M extends EntityModel<T>> void render(ItemStack stack, SlotContext ctx, PoseStack pose,
                                                                          RenderLayerParent<T, M> parent, MultiBufferSource buffers, int light,
                                                                          float limbSwing, float limbSwingAmount, float partialTicks,
                                                                          float ageInTicks, float netHeadYaw, float headPitch) {
        if (!(parent.getModel() instanceof HumanoidModel<?> hm)) return;
        switch (spec.kind()) {
            case "outfit" -> outfit(hm, pose, buffers, light, spec.id());
            case "kigurumi" -> {
                outfit(hm, pose, buffers, light, spec.id());
                head(hm, pose, buffers, light, spec.id() + "_hood");
                if (spec.tail()) tail(hm, pose, buffers, light, spec.id() + "_tail", limbSwing, limbSwingAmount, ageInTicks);
            }
            case "back_cape", "back_wings", "back_float", "back_static" -> back(hm, pose, buffers, light, limbSwingAmount, ageInTicks);
            default -> {
                if (spec.slot().equals("cos_tail")) tail(hm, pose, buffers, light, spec.id(), limbSwing, limbSwingAmount, ageInTicks);
                else head(hm, pose, buffers, light, spec.id());
            }
        }
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    private void outfit(HumanoidModel<?> hm, PoseStack pose, MultiBufferSource buffers, int light, String id) {
        if (outfit == null) outfit = new HumanoidModel<>(Minecraft.getInstance().getEntityModels().bakeLayer(CosmeticsClient.OUTFIT));
        ((HumanoidModel) hm).copyPropertiesTo(outfit);
        outfit.setAllVisible(true);
        ResourceLocation tex = ResourceLocation.fromNamespaceAndPath(JsnCosmetics.MODID, "textures/outfit/" + id + ".png");
        outfit.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(tex)), light, OverlayTexture.NO_OVERLAY);
    }

    /** 頭について動く（耳・帽子・お面・フード） */
    private void head(HumanoidModel<?> hm, PoseStack pose, MultiBufferSource buffers, int light, String model) {
        pose.pushPose();
        hm.head.translateAndRotate(pose);
        pose.mulPose(Axis.ZP.rotationDegrees(180));
        pose.translate(-0.5, 0, -0.5);
        draw(pose, buffers, light, model);
        pose.popPose();
    }

    /** 腰について、ゆらゆらゆれる（しっぽ） */
    private void tail(HumanoidModel<?> hm, PoseStack pose, MultiBufferSource buffers, int light, String model,
                      float limbSwing, float limbSwingAmount, float ageInTicks) {
        pose.pushPose();
        hm.body.translateAndRotate(pose);
        pose.mulPose(Axis.ZP.rotationDegrees(180));
        pose.translate(-0.5, -0.75, -0.5);
        float sway = (float) Math.sin(ageInTicks * 0.09f) * 9f + (float) Math.sin(limbSwing * 0.6f) * limbSwingAmount * 18f;
        pose.translate(0.5, 1 / 16f, 10 / 16f);
        pose.mulPose(Axis.YP.rotationDegrees(sway));
        pose.mulPose(Axis.XP.rotationDegrees(-limbSwingAmount * 15f));
        pose.translate(-0.5, -1 / 16f, -10 / 16f);
        draw(pose, buffers, light, model);
        pose.popPose();
    }

    /**
     * 背中について動く。
     * ・マント：肩を軸に、歩くほど後ろへなびく
     * ・翼：左右それぞれ背中を軸に、ゆっくり羽ばたく
     * ・浮かぶ飾り：ふわふわ上下する
     */
    private void back(HumanoidModel<?> hm, PoseStack pose, MultiBufferSource buffers, int light, float limbSwingAmount, float ageInTicks) {
        pose.pushPose();
        hm.body.translateAndRotate(pose);
        pose.mulPose(Axis.ZP.rotationDegrees(180));
        pose.translate(-0.5, -0.75, -0.5);
        String id = spec.id();
        switch (spec.kind()) {
            case "back_cape" -> {
                float a = Math.min(55f, 6f + limbSwingAmount * 40f) + (float) Math.sin(ageInTicks * 0.08f) * 2f;
                pose.translate(0, 12 / 16f, 10.4f / 16f);
                pose.mulPose(Axis.XP.rotationDegrees(-a));
                pose.translate(0, -12 / 16f, -10.4f / 16f);
                draw(pose, buffers, light, id);
            }
            case "back_wings" -> {
                float fold = 22f + (float) Math.sin(ageInTicks * 0.12f) * 10f + limbSwingAmount * 8f;
                wing(pose, buffers, light, id + "_l", 7.6f, fold);
                wing(pose, buffers, light, id + "_r", 8.4f, -fold);
            }
            case "back_float" -> {
                pose.translate(0, Math.sin(ageInTicks * 0.1f) * 0.6f / 16f, 0);
                draw(pose, buffers, light, id);
            }
            default -> draw(pose, buffers, light, id);
        }
        pose.popPose();
    }

    private static void wing(PoseStack pose, MultiBufferSource buffers, int light, String model, float px, float deg) {
        pose.pushPose();
        pose.translate(px / 16f, 0, 10.8f / 16f);
        pose.mulPose(Axis.YP.rotationDegrees(deg));
        pose.translate(-px / 16f, 0, -10.8f / 16f);
        draw(pose, buffers, light, model);
        pose.popPose();
    }

    private static void draw(PoseStack pose, MultiBufferSource buffers, int light, String model) {
        BakedModel m = Minecraft.getInstance().getModelManager().getModel(CosmeticsClient.model(model));
        Minecraft.getInstance().getBlockRenderer().getModelRenderer().renderModel(pose.last(), buffers.getBuffer(Sheets.cutoutBlockSheet()),
                null, m, 1f, 1f, 1f, light, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, null);
    }
}
